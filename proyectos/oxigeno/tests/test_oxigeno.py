"""Pruebas sin red real: el parser contra respuestas guardadas (con datos de
abonado reemplazados) y el cliente contra un equipo MML simulado en localhost."""

import json
import pathlib
import socket
import threading
import unittest

from oxigeno.consulta import normalizar_msisdn
from oxigeno.mml import MmlClient, MmlError
from oxigeno.respuesta import parsear

FIXTURES = pathlib.Path(__file__).parent / "fixtures"


class TestParser(unittest.TestCase):
    def setUp(self):
        self.r = parsear((FIXTURES / "udm_lst_sub_ok.txt").read_text())

    def test_cabecera(self):
        self.assertEqual(self.r["equipo"], "USCDB")
        self.assertEqual(self.r["comando"], 'LST SUB: ISDN="595900000000";')
        self.assertEqual(self.r["retcode"], 0)
        self.assertTrue(self.r["ok"])
        self.assertEqual(self.r["total"], 50)

    def test_campos_sueltos_quedan_como_texto(self):
        d = self.r["datos"]
        self.assertEqual(d["IMSI"], "744050000000000")
        self.assertEqual(d["CardType"], "USIM")
        self.assertEqual(d["HLRSN"], "1")

    def test_seccion_vacia(self):
        self.assertIs(self.r["datos"]["SABLOCK"], True)

    def test_seccion_mixta_items_y_clave(self):
        bs = self.r["datos"]["Basic Service"]
        self.assertEqual(bs["DefaultCall"], "Telephony (TS11)")
        self.assertEqual(len(bs["items"]), 5)
        self.assertIn("General-DataCDS  (BS30)", bs["items"])

    def test_seccion_solo_claves(self):
        self.assertEqual(self.r["datos"]["ODB Data"], {"ODBOC": "BOIC", "ODBROAM": "BROHPLMNC"})
        self.assertEqual(len(self.r["datos"]["SS Data"]), 15)

    def test_grupos_repetidos(self):
        gprs = self.r["datos"]["GPRS Data"]
        self.assertEqual(gprs, [{"CNTXID": "1", "APNTPLID": "1"}, {"CNTXID": "2", "APNTPLID": "0"}])

    def test_grupos_con_claves_sueltas_al_final(self):
        eps = self.r["datos"]["EPS Data"]
        self.assertEqual(len(eps["grupos"]), 4)
        self.assertEqual(eps["grupos"][3], {"CNTXID": "4", "APNTPLID": "98"})
        self.assertEqual(eps["SMDP"], "MSC")
        self.assertEqual(eps["RROption"], "ALL_PLMNS")

    def test_error(self):
        r = parsear((FIXTURES / "udm_lgi_error.txt").read_text())
        self.assertFalse(r["ok"])
        self.assertEqual(r["retcode"], 1013)
        self.assertEqual(r["mensaje"], "Username or password incorrect")

    def test_dynsub_claves_partidas_en_dos_lineas(self):
        r = parsear((FIXTURES / "udm_lst_dynsub_ok.txt").read_text())
        self.assertTrue(r["ok"])
        self.assertEqual(r["total"], 81)
        d = r["datos"]
        self.assertEqual(d["ISDN"], "595900000000")
        gsm = d["Dynamic Status Information For GSM"]
        self.assertEqual(gsm["RoamingRestrictInMscDueToUnsupportedFeature"], "FALSE")
        self.assertEqual(gsm["CsUplStatus"], "Normal")
        self.assertNotIn("items", gsm)
        lcs = d["Supported LCS"]
        self.assertEqual(lcs, {"MSC Supported LCS Capability Set1": "FALSE",
                               "MSC Supported LCS Capability Set2": "FALSE",
                               "SGSN Supported LCS Capability Set2": "FALSE"})
        self.assertEqual(d["ODB Supported Features For GPRS"]["Barring of Packet Oriented Services"], "TRUE")
        self.assertEqual(d["Short Message Dynamic Data for GSM"]["MNRR"], "No Reason for Non-GPRS")
        self.assertEqual(len(d["Resend Information"]), 11)

    def test_upcf_abonado_inexistente(self):
        r = parsear((FIXTURES / "upcf_lst_psrv_noexiste.txt").read_text())
        self.assertFalse(r["ok"])
        self.assertEqual(r["retcode"], 12302)
        self.assertEqual(r["mensaje"], "The subscriber does not exist")

    def test_sin_retcode(self):
        self.assertFalse(parsear("basura")["ok"])


class TestMsisdn(unittest.TestCase):
    def test_formatos_validos(self):
        for entrada in ["981123456", "0981123456", "595981123456", "+595 981 123 456"]:
            self.assertEqual(normalizar_msisdn(entrada), "595981123456")

    def test_formatos_invalidos(self):
        for entrada in ["12345", "881123456", '981123456";RMV', ""]:
            with self.assertRaises(ValueError):
                normalizar_msisdn(entrada)


class EquipoSimulado:
    """Servidor MML mínimo: acepta un LGI con la clave 'secreta' y responde
    LST con la respuesta guardada. Registra los comandos recibidos."""

    def __init__(self):
        self.recibidos = []
        self.srv = socket.socket()
        self.srv.bind(("127.0.0.1", 0))
        self.srv.listen(1)
        self.port = self.srv.getsockname()[1]
        threading.Thread(target=self._atender, daemon=True).start()

    def _atender(self):
        conn, _ = self.srv.accept()
        buf = b""
        with conn:
            while True:
                datos = conn.recv(4096)
                if not datos:
                    return
                buf += datos
                while b"\r\n" in buf:
                    linea, buf = buf.split(b"\r\n", 1)
                    cmd = linea.decode()
                    self.recibidos.append(cmd)
                    if cmd.startswith("LGI"):
                        rc = "0 Operation is successful" if 'PWD="secreta"' in cmd else "1013 Username or password incorrect"
                        conn.sendall(f"+++    USCDB    x\r\nRETCODE = {rc}\r\n\r\n---    END\r\n".encode())
                    elif cmd.startswith("LST"):
                        # Se manda en dos partes para probar la lectura por trozos
                        resp = (FIXTURES / "udm_lst_sub_ok.txt").read_bytes().replace(b"\n", b"\r\n")
                        conn.sendall(resp[:100])
                        conn.sendall(resp[100:])
                    elif cmd.startswith("LGO"):
                        conn.sendall(b"RETCODE = 0 ok\r\n---    END\r\n")


class TestCliente(unittest.TestCase):
    def test_login_consulta_y_logout(self):
        eq = EquipoSimulado()
        with MmlClient("127.0.0.1", eq.port, timeout=5) as c:
            c.login("lared", "secreta")
            texto = c.consultar('LST SUB: ISDN="595900000000";')
        self.assertTrue(parsear(texto)["ok"])
        self.assertTrue(eq.recibidos[0].startswith('LGI: HLRSN=1, OPNAME="lared"'))
        self.assertEqual(eq.recibidos[-1], "LGO:;")

    def test_login_rechazado_sin_mostrar_la_clave(self):
        eq = EquipoSimulado()
        with MmlClient("127.0.0.1", eq.port, timeout=5) as c:
            with self.assertRaises(MmlError) as ctx:
                c.login("lared", "incorrecta")
        self.assertEqual(ctx.exception.retcode, 1013)
        self.assertNotIn("incorrecta", str(ctx.exception))

    def test_rechaza_comandos_de_escritura(self):
        c = MmlClient("127.0.0.1", 1)
        c._logueado = True
        for cmd in ['SND CANCELC: ISDN="595900000000", DEST=ALL;',
                    'RMV PSUB: USRIDENTIFIER="595900000000";',
                    'ADD PSRV: USRIDENTIFIER="595900000000";',
                    'LGI: OPNAME="x";']:
            with self.assertRaises(MmlError):
                c.consultar(cmd)


def _respuesta(cuerpo, retcode="0 SUCCESS0001:Operation is successful"):
    return f"+++    USCDB    2026-11-30 10:00:00\r\n%%X;%%\r\nRETCODE = {retcode}\r\n\r\n{cuerpo}\r\n---    END\r\n"


class ClienteFalso:
    """Responde según el comando. OPTGPRS trae plantillas repetidas, EPS da
    error de red y VOLTETAG responde con otro texto de éxito."""

    def __init__(self):
        self.recibidos = []

    def consultar(self, comando):
        self.recibidos.append(comando)
        if comando.startswith("LST OPTGPRS"):
            return _respuesta("CNTXID = 1\r\nAPNTPLID = 7\r\nQOSTPLID = 3\r\n"
                              "CNTXID = 2\r\nAPNTPLID = 7\r\nEPS_QOSTPLID = 12\r\n\r\nTotal count = 6")
        if comando.startswith("LST EPS:"):
            raise MmlError("Sin respuesta completa del equipo en 15 s")
        if comando.startswith("LST VOLTETAG"):
            return _respuesta("VOLTETAG = TRUE", retcode="0 Operation succeeded")
        return _respuesta("IMSI = 744050000000000\r\n\r\nTotal count = 1")


class TestTodas(unittest.TestCase):
    ISDN = "595900000000"

    def setUp(self):
        from oxigeno.consulta import correr_todas
        self.cliente = ClienteFalso()
        self.filas = correr_todas(self.cliente, "udm", self.ISDN)

    def test_orden_y_plantillas_despues_de_optgprs(self):
        cons = [f["consulta"] for f in self.filas]
        self.assertEqual(cons, ["termstate", "eps", "voltetag", "optgprs",
                                "apntpl", "qostpl", "epsqostpl",
                                "sgsnnum", "subdetail", "dynsub"])
        self.assertIn("LST APNTPL: HLRSN=1, TPLID=7;", self.cliente.recibidos)
        self.assertEqual(self.filas[3]["plantillas"], ["apntpl 7", "qostpl 3", "epsqostpl 12"])

    def test_un_error_no_corta_los_demas(self):
        eps = self.filas[1]
        self.assertFalse(eps["ok"])
        self.assertIn("Sin respuesta", eps["error"])
        self.assertTrue(self.filas[-1]["ok"])

    def test_resumen_sin_datos_del_abonado(self):
        texto = json.dumps(self.filas)
        self.assertNotIn(self.ISDN, texto)
        self.assertNotIn("744050000000000", texto)
        self.assertIn('ISDN=\\"595XXXXXXXXX\\"', texto)

    def test_marca_si_el_retcode_es_el_que_espera_nestor(self):
        por = {f["consulta"]: f for f in self.filas}
        self.assertTrue(por["termstate"]["retcode_como_espera_nestor"])
        self.assertTrue(por["voltetag"]["ok"])
        self.assertFalse(por["voltetag"]["retcode_como_espera_nestor"])

    def test_solo_lectura_y_sin_depvlr(self):
        from oxigeno.consulta import CONSULTAS
        for tipo in CONSULTAS.values():
            for plantilla in tipo.values():
                self.assertRegex(plantilla, r"^(LST|GET) ")
                self.assertNotIn("DEPVLR", plantilla)


class TestVerificar(unittest.TestCase):
    def test_linea_de_personal_sin_mostrar_datos(self):
        from oxigeno.verificar import consultar_udm, tapar
        eq = EquipoSimulado()
        r = consultar_udm("127.0.0.1", ["595900000000"], "lared", "secreta", 5, port=eq.port)
        self.assertEqual(r["595900000000"][:2], ("SÍ, existe en el UDM", True))
        self.assertEqual(r["595900000000"][2], "744050000000000")
        self.assertEqual(tapar("595900000000"), "…000")

    def test_formatos_de_identificador(self):
        from oxigeno.verificar import identificadores
        f = dict(identificadores("595900000000", "744050000000000"))
        self.assertEqual(f, {"595…": "595900000000", "sin 595": "900000000",
                             "0 + 9 díg.": "0900000000", "IMSI": "744050000000000"})


if __name__ == "__main__":
    unittest.main()
