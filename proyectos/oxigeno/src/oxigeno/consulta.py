"""Consulta de solo lectura a los equipos Huawei de Oxígeno, con salida en JSON.

Ejemplos:
    python3 -m oxigeno.consulta --equipo udm-car --msisdn 981123456
    python3 -m oxigeno.consulta --equipo udm-car --msisdn 981123456 --consulta dynsub
    python3 -m oxigeno.consulta --equipo upcf-car --msisdn 981123456 --consulta psrv --crudo
    python3 -m oxigeno.consulta --equipo udm-car --consulta apntpl --tplid 1
    python3 -m oxigeno.consulta --equipo udm-car --msisdn 981123456 --todas

Credenciales (nunca en el código ni en git):
    OXI_USUARIO          usuario MML (por defecto: lared)
    OXI_PASS_UDM         contraseña para los UDM
    OXI_PASS_UPCF        contraseña para los UPCF
Si la variable no está, la contraseña se pide por teclado sin mostrarla.
"""

import argparse
import getpass
import json
import os
import re
import sys
import time

from .mml import MmlClient, MmlError
from .respuesta import parsear

EQUIPOS = {
    "udm-car":  {"host": "10.148.48.88", "tipo": "udm"},
    "udm-fra":  {"host": "10.148.37.88", "tipo": "udm"},
    "upcf-car": {"host": "10.148.50.89", "tipo": "upcf"},
    "upcf-fra": {"host": "10.148.39.89", "tipo": "upcf"},
}

# Plantillas tomadas del backend viejo (hss.py y upcc.py), con los mismos
# parámetros. Todas son de lectura. A propósito no se incluyen:
#   - GET TERMSTATE con OnHLR=DEPVLR (getLocationForce): obliga al HSS a
#     preguntarle al VLR, o sea que genera actividad en la red.
#   - SND CANCELC, ADD/RMV PSUB, ADD PSRV: modifican la red.
CONSULTAS = {
    "udm": {
        "sub":       'LST SUB: ISDN="{isdn}";',
        "subdetail": 'LST SUB: ISDN="{isdn}", DETAIL=TRUE;',
        "dynsub":    'LST DYNSUB: ISDN="{isdn}", CONTENT=ALL;',
        "termstate": 'GET TERMSTATE: ISDN="{isdn}", OnHLR=FALSE, LOCATION=TRUE, STATUS=TRUE, DetailFLAG=TRUE;',
        "eps":       'LST EPS: ISDN="{isdn}";',
        "voltetag":  'LST VOLTETAG: ISDN="{isdn}";',
        "optgprs":   'LST OPTGPRS: ISDN="{isdn}";',
        "sgsnnum":   'LST SGSNNUM: ISDN="{isdn}";',
        # getMme en hss.py: existe pero el código viejo no la llama. Muestra
        # en qué MME (4G) está registrada la línea.
        "mmeinfo":   'LST MMEINFO: ISDN="{isdn}";',
        "apntpl":    'LST APNTPL: HLRSN=1, TPLID={tplid};',
        "qostpl":    'LST QOSTPL: HLRSN=1, TPLID={tplid};',
        "epsqostpl": 'LST EPSQOSTPL: HLRSN=1, TPLID={tplid};',
    },
    "upcf": {
        "psrv":   'LST PSRV: USRIDENTIFIER="{isdn}";',
        "pquota": 'LST PQUOTA: USRIDENTIFIER="{isdn}", REALTIMEFLAG=True;',
    },
}
CONSULTA_DEFECTO = {"udm": "sub", "upcf": "psrv"}
# Consultas que van por número de plantilla (TPLID) y no por número de línea.
POR_PLANTILLA = {"apntpl", "qostpl", "epsqostpl"}

# Lo que corre --todas, en el orden de hss.lstHtml y upcc.getHtml, con la
# pestaña del front viejo donde se muestra cada una.
TODAS = {
    "udm": [
        ("termstate", "1 Localización"),
        ("eps",       "2 EPS (4G)"),
        ("voltetag",  "3 VoLTE"),
        ("optgprs",   "4 APN"),  # + una consulta por cada plantilla que traiga
        ("sgsnnum",   "5 SGSN"),
        ("subdetail", "6 Categorías"),
        ("dynsub",    "Resumen (lstSummary)"),
    ],
    "upcf": [
        ("psrv",   "7 PCRF"),
        ("pquota", "7 PCRF"),
    ],
}
# En la pestaña 4, cada plantilla que trae OPTGPRS se consulta para mostrar su nombre.
PLANTILLAS_OPTGPRS = {"APNTPLID": "apntpl", "QOSTPLID": "qostpl", "EPS_QOSTPLID": "epsqostpl"}
MAX_PLANTILLAS = 30
# hss.py compara la línea del RETCODE contra este texto exacto. Si el UDM
# nuevo responde distinto, esa pestaña queda vacía en el código viejo.
RETCODE_NESTOR = "RETCODE = 0 SUCCESS0001:Operation is successful"
ISDN_OCULTO = "595XXXXXXXXX"


def normalizar_msisdn(texto):
    """Acepta 0981123456, 981123456, 595981123456 o +595 981 123 456 y
    devuelve 595981123456. Rechaza cualquier otra cosa, incluso un número
    válido con caracteres de más (no los limpia en silencio)."""
    if not re.fullmatch(r"\+?[\d\s\-()]+", texto or ""):
        raise ValueError(f"Número no válido: {texto!r} (solo dígitos, espacios, + y -)")
    digitos = re.sub(r"\D", "", texto)
    if digitos.startswith("595"):
        digitos = digitos[3:]
    digitos = digitos.lstrip("0")
    if not re.fullmatch(r"9\d{8}", digitos):
        raise ValueError(f"Número no válido: {texto!r} (se esperan 9 dígitos que empiecen con 9)")
    return "595" + digitos


def obtener_password(tipo):
    variable = f"OXI_PASS_{tipo.upper()}"
    valor = os.environ.get(variable)
    if valor:
        return valor
    return getpass.getpass(f"Contraseña MML para {tipo.upper()} ({variable} no está definida): ")


def plantillas_de_optgprs(texto):
    """Devuelve [(consulta, tplid), ...] sin repetir, a partir de la respuesta
    de LST OPTGPRS, como hace hss.lstHtml para la pestaña 4."""
    vistas = []
    patron = r"^\s*(APNTPLID|QOSTPLID|EPS_QOSTPLID)\s*=\s*(\d+)\s*$"
    for clave, tplid in re.findall(patron, texto, re.MULTILINE):
        par = (PLANTILLAS_OPTGPRS[clave], tplid)
        if par not in vistas:
            vistas.append(par)
    return vistas[:MAX_PLANTILLAS]


def linea_retcode(texto):
    m = re.search(r"^\s*(RETCODE\s*=.*?)\s*$", texto, re.MULTILINE)
    return m.group(1) if m else None


def correr_todas(cliente, tipo, isdn, detalle=False, crudo=False):
    """Corre todas las consultas de lectura del equipo en una sola sesión,
    como el backend viejo, y devuelve un resultado por comando.

    Sin 'detalle' ni 'crudo' el resultado no trae datos del abonado: el número
    aparece tapado en el comando y solo van retcode, mensaje, total y tiempos.
    Un error en un comando no corta los demás."""
    pendientes = [(c, pestaña, {"isdn": isdn}) for c, pestaña in TODAS[tipo]]
    resultados = []
    while pendientes:
        consulta, pestaña, valores = pendientes.pop(0)
        comando = CONSULTAS[tipo][consulta].format(**valores)
        fila = {"pestaña": pestaña, "consulta": consulta,
                "comando": comando.replace(isdn, ISDN_OCULTO)}
        inicio = time.monotonic()
        try:
            texto = cliente.consultar(comando)
        except MmlError as e:
            fila.update(ok=False, error=str(e), ms=round((time.monotonic() - inicio) * 1000))
            resultados.append(fila)
            continue
        fila["ms"] = round((time.monotonic() - inicio) * 1000)
        r = parsear(texto)
        fila.update(ok=r["ok"], retcode=r["retcode"], mensaje=r["mensaje"], total=r["total"],
                    retcode_como_espera_nestor=(linea_retcode(texto) == RETCODE_NESTOR))
        if consulta == "optgprs" and r["ok"]:
            nuevas = plantillas_de_optgprs(texto)
            fila["plantillas"] = [f"{c} {t}" for c, t in nuevas]
            # Van justo después de OPTGPRS, como en la pestaña 4.
            pendientes[0:0] = [(c, pestaña, {"tplid": t}) for c, t in nuevas]
        if detalle:
            fila["datos"] = r["datos"]
        if crudo:
            fila["crudo"] = texto
        resultados.append(fila)
    return resultados


def main(argv=None):
    p = argparse.ArgumentParser(description="Consulta de solo lectura a UDM/UPCF Huawei, salida JSON")
    p.add_argument("--equipo", required=True, choices=sorted(EQUIPOS))
    p.add_argument("--msisdn", help="Número de línea, ej. 981123456")
    p.add_argument("--consulta", help="UDM: " + ", ".join(CONSULTAS["udm"])
                   + ". UPCF: " + ", ".join(CONSULTAS["upcf"]))
    p.add_argument("--tplid", help="Número de plantilla, para apntpl, qostpl y epsqostpl")
    p.add_argument("--todas", action="store_true",
                   help="Corre todas las consultas del equipo en una sesión y muestra un resumen sin datos del abonado")
    p.add_argument("--detalle", action="store_true", help="Con --todas: agrega los datos de cada respuesta")
    p.add_argument("--crudo", action="store_true", help="Imprime la respuesta del equipo sin convertir")
    p.add_argument("--timeout", type=float, default=15.0)
    args = p.parse_args(argv)

    equipo = EQUIPOS[args.equipo]
    tipo = equipo["tipo"]
    if args.todas and args.consulta:
        p.error("--todas y --consulta no van juntas")
    if args.detalle and not args.todas:
        p.error("--detalle es solo para --todas")
    consulta = None if args.todas else (args.consulta or CONSULTA_DEFECTO[tipo])
    if consulta and consulta not in CONSULTAS[tipo]:
        p.error(f"La consulta '{consulta}' no existe para {tipo.upper()}. Opciones: {', '.join(CONSULTAS[tipo])}")

    valores = {}
    if consulta in POR_PLANTILLA:
        if not args.tplid or not re.fullmatch(r"\d{1,6}", args.tplid):
            p.error(f"'{consulta}' necesita --tplid con un número de plantilla (solo dígitos)")
        valores["tplid"] = args.tplid
    else:
        if not args.msisdn:
            p.error("Falta --msisdn")
        try:
            valores["isdn"] = normalizar_msisdn(args.msisdn)
        except ValueError as e:
            p.error(str(e))

    usuario = os.environ.get("OXI_USUARIO", "lared")
    password = obtener_password(tipo)

    try:
        with MmlClient(equipo["host"], timeout=args.timeout) as cliente:
            inicio = time.monotonic()
            cliente.login(usuario, password)
            login_ms = round((time.monotonic() - inicio) * 1000)
            if args.todas:
                filas = correr_todas(cliente, tipo, valores["isdn"], args.detalle, args.crudo)
            else:
                texto = cliente.consultar(CONSULTAS[tipo][consulta].format(**valores))
            total_ms = round((time.monotonic() - inicio) * 1000)
    except MmlError as e:
        print(json.dumps({"ok": False, "error": str(e), "retcode": e.retcode},
                         ensure_ascii=False, indent=2))
        return 1

    if args.todas:
        bien = sum(1 for f in filas if f["ok"])
        salida = {
            "equipo": args.equipo, "host": equipo["host"],
            "ok": bien == len(filas), "comandos": len(filas), "comandos_ok": bien,
            "login_ms": login_ms, "total_ms": total_ms,
            "resultados": filas,
        }
        print(json.dumps(salida, ensure_ascii=False, indent=2))
        return 0 if salida["ok"] else 2

    if args.crudo:
        print(texto)
        return 0
    resultado = parsear(texto)
    resultado["consulta"] = {"equipo": args.equipo, "host": equipo["host"], "tipo": consulta}
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0 if resultado["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
