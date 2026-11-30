"""Verifica rápido varias líneas: si son de Personal y si tienen perfil en el PCRF.

Uso:
    python3 -m oxigeno.verificar 972000000 981000000 0971000000
    python3 -m oxigeno.verificar --sitio fra 972000000

Por cada número hace dos consultas de lectura, en una sola sesión por equipo:
    UDM:  LST SUB   -> ¿existe en el padrón de Personal? ¿el IMSI empieza con 74405?
    UPCF: LST PSRV  -> ¿tiene perfil en el PCRF?

La salida no muestra el número completo ni el IMSI: se puede compartir.
Las contraseñas van por OXI_PASS_UDM y OXI_PASS_UPCF, o se piden una vez.
"""

import argparse
import os
import re
import sys

from .consulta import CONSULTAS, EQUIPOS, normalizar_msisdn, obtener_password
from .mml import PUERTO_MML, MmlClient, MmlError
from .respuesta import parsear

IMSI_PERSONAL = "74405"  # MCC 744 (Paraguay) + MNC 05 (Personal)


def tapar(isdn):
    return "…" + isdn[-3:]


def consultar_udm(host, numeros, usuario, password, timeout, port=PUERTO_MML):
    """Devuelve {isdn: (texto_estado, imsi_personal, imsi)}. El IMSI no se imprime:
    solo se usa para --formatos."""
    salida = {}
    with MmlClient(host, port, timeout=timeout) as c:
        c.login(usuario, password)
        for isdn in numeros:
            try:
                r = parsear(c.consultar(CONSULTAS["udm"]["sub"].format(isdn=isdn)))
            except MmlError as e:
                salida[isdn] = (f"error: {e}", None, None)
                continue
            if r["ok"]:
                imsi = str(r["datos"].get("IMSI", ""))
                salida[isdn] = ("SÍ, existe en el UDM", imsi.startswith(IMSI_PERSONAL) if imsi else None,
                               imsi if re.fullmatch(r"\d{14,15}", imsi) else None)
            elif r["retcode"] == 3001:
                salida[isdn] = ("NO, no está en el UDM", None, None)
            else:
                salida[isdn] = (f"? RETCODE {r['retcode']} {r['mensaje']}", None, None)
    return salida


def consultar_upcf(host, numeros, usuario, password, timeout, port=PUERTO_MML):
    """Devuelve {isdn: texto_estado}."""
    salida = {}
    with MmlClient(host, port, timeout=timeout) as c:
        c.login(usuario, password)
        for isdn in numeros:
            try:
                r = parsear(c.consultar(CONSULTAS["upcf"]["psrv"].format(isdn=isdn)))
            except MmlError as e:
                salida[isdn] = f"error: {e}"
                continue
            if r["ok"]:
                salida[isdn] = "SÍ, tiene perfil"
            elif r["retcode"] == 12302:
                salida[isdn] = "NO (12302)"
            else:
                salida[isdn] = f"? RETCODE {r['retcode']} {r['mensaje']}"
    return salida


def identificadores(isdn, imsi):
    """Formatos de USRIDENTIFIER a probar en el UPCF. Todos son solo dígitos."""
    formatos = [("595…", isdn), ("sin 595", isdn[3:]), ("0 + 9 díg.", "0" + isdn[3:])]
    if imsi:
        formatos.append(("IMSI", imsi))
    return formatos


def probar_formatos(host, udm, usuario, password, timeout, port=PUERTO_MML):
    """Para cada línea que existe en el UDM, prueba LST PSRV con cada formato.
    Devuelve {isdn: {formato: resultado}}."""
    salida = {}
    with MmlClient(host, port, timeout=timeout) as c:
        c.login(usuario, password)
        for isdn, (_, _, imsi) in udm.items():
            if imsi is None:
                continue
            salida[isdn] = {}
            for nombre, ident in identificadores(isdn, imsi):
                try:
                    r = parsear(c.consultar(CONSULTAS["upcf"]["psrv"].format(isdn=ident)))
                    salida[isdn][nombre] = "OK" if r["ok"] else str(r["retcode"])
                except MmlError as e:
                    salida[isdn][nombre] = "error"
    return salida


def imprimir(filas):
    anchos = [max(len(f[i]) for f in filas) for i in range(len(filas[0]))]
    for i, f in enumerate(filas):
        print("  ".join(c.ljust(a) for c, a in zip(f, anchos)).rstrip())
        if i == 0:
            print("  ".join("-" * a for a in anchos))


def main(argv=None):
    p = argparse.ArgumentParser(description="¿Es de Personal? ¿Tiene PCRF? Para varias líneas, sin mostrar datos del abonado")
    p.add_argument("numeros", nargs="+", help="Números de línea, ej. 972000000")
    p.add_argument("--sitio", choices=["car", "fra"], default="car")
    p.add_argument("--sin-upcf", action="store_true", help="Solo consulta el UDM")
    p.add_argument("--formatos", action="store_true",
                   help="Prueba LST PSRV en el UPCF con varios formatos de identificador (595…, sin 595, 0…, IMSI)")
    p.add_argument("--timeout", type=float, default=15.0)
    args = p.parse_args(argv)

    numeros = []
    for n in args.numeros:
        try:
            isdn = normalizar_msisdn(n)
        except ValueError as e:
            p.error(str(e))
        if isdn not in numeros:
            numeros.append(isdn)

    usuario = os.environ.get("OXI_USUARIO", "lared")
    pass_udm = obtener_password("udm")
    pass_upcf = None if args.sin_upcf else obtener_password("upcf")

    try:
        udm = consultar_udm(EQUIPOS[f"udm-{args.sitio}"]["host"], numeros, usuario, pass_udm, args.timeout)
    except MmlError as e:
        print(f"No se pudo consultar el UDM: {e}")
        return 1
    upcf = {}
    if not args.sin_upcf:
        try:
            upcf = consultar_upcf(EQUIPOS[f"upcf-{args.sitio}"]["host"], numeros, usuario, pass_upcf, args.timeout)
        except MmlError as e:
            print(f"No se pudo consultar el UPCF: {e}")

    filas = [("Línea", "¿De Personal? (UDM)", "IMSI 74405", "PCRF (UPCF)")]
    for isdn in numeros:
        estado, imsi_ok, _ = udm[isdn]
        imsi = "sí" if imsi_ok else ("NO (portada o roaming)" if imsi_ok is False else "-")
        filas.append((tapar(isdn), estado, imsi, upcf.get(isdn, "-")))
    imprimir(filas)

    if args.formatos and not args.sin_upcf:
        try:
            res = probar_formatos(EQUIPOS[f"upcf-{args.sitio}"]["host"], udm, usuario, pass_upcf, args.timeout)
        except MmlError as e:
            print(f"No se pudo probar formatos en el UPCF: {e}")
            return 1
        if res:
            print("\nLST PSRV en el UPCF según el identificador (OK = lo encontró):")
            nombres = ["595…", "sin 595", "0 + 9 díg.", "IMSI"]
            filas = [tuple(["Línea"] + nombres)]
            for isdn, r in res.items():
                filas.append(tuple([tapar(isdn)] + [r.get(n, "-") for n in nombres]))
            imprimir(filas)
    return 0


if __name__ == "__main__":
    sys.exit(main())
