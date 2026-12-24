"""Casos locales, con fichas sintéticas. No requieren red ni Clave SOL."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import app
from consulta import extraer
from test_killa import RUC, PEDIDO

FICHA = """Consulta RUC
Número de RUC:
20145496170 - UNIVERSIDAD NACIONAL DEL ALTIPLANO PUNO
Tipo Contribuyente:
UNIVERSIDADES
Nombre Comercial:
-
Estado del Contribuyente:
ACTIVO
Condición del Contribuyente:
HABIDO
Domicilio Fiscal:
DIRECCIÓN DE PRUEBA
"""


class ConsultaWeb(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        original = app.DB
        self.addCleanup(setattr, app, "DB", original)
        app.DB = Path(tmp.name) / "caja.sqlite"
        app.iniciar()
        self.c = app.app.test_client()

    def enviar(self, texto=FICHA, ruc=RUC, canal="pegado"):
        return self.c.post(
            "/api/ruc/comparar", json=dict(ruc=ruc, texto=texto, canal=canal)
        )

    def test_texto_multilinea(self):
        resultado = self.enviar().json
        self.assertEqual(resultado["diferencias"], [])
        self.assertTrue(resultado["pase"])
        self.assertNotIn("DIRECCIÓN", str(resultado))

    def test_formato_compacto(self):
        ficha = " ".join(
            FICHA.replace("Número", "Numero")
            .replace("Condición", "Condicion")
            .lower()
            .split()
        )
        self.assertEqual(
            extraer(ficha, RUC)["nombre"], "UNIVERSIDAD NACIONAL DEL ALTIPLANO PUNO"
        )

    def test_ruc_ajeno(self):
        self.assertEqual(self.enviar(ruc="20100047218").status_code, 400)

    def test_formato_invalido(self):
        for valor in (
            None,
            "",
            FICHA + FICHA,
            "Verificación de seguridad",
            FICHA.split("Estado")[0],
        ):
            self.assertEqual(self.enviar(valor).status_code, 400)

    def test_diferencias(self):
        for k, a, b in (
            ("nombre", "PUNO", "PUNOO"),
            ("estado", "ACTIVO", "BAJA DE OFICIO"),
            ("condicion", "HABIDO", "NO HABIDO"),
        ):
            r = self.enviar(FICHA.replace(a, b)).json
            self.assertEqual(r["diferencias"], [k])
            self.assertIsNone(r["pase"])

    def test_sin_fila_local(self):
        otro = "20999999990"
        r = self.enviar(FICHA.replace(RUC, otro), otro).json
        self.assertIsNone(r["local"])
        self.assertIsNone(r["pase"])

    def test_referencia_ajena(self):
        pase = self.enviar().json["pase"]
        for datos in (
            dict(PEDIDO, ruc="20100047218", pase=pase),
            dict(PEDIDO, pase="invalida"),
        ):
            self.assertEqual(self.c.post("/api/ventas", json=datos).status_code, 400)
        self.assertEqual(self.c.get("/api/caja").json["ventas"], [])

    def test_trazabilidad(self):
        for i, canal in enumerate(["extension", "pegado"]):
            pase = self.enviar(canal=canal).json["pase"]
            datos = dict(PEDIDO, clave=f"consulta-{i}", pase=pase)
            v = app.registrar(datos)
            self.assertEqual(v, app.registrar(datos))
            self.assertEqual(v["origen"]["canal"], canal)
            self.assertNotIn("pase", v)
            self.assertNotIn("DIRECCIÓN", str(v))

    def test_respaldo_local(self):
        self.assertEqual(app.registrar(PEDIDO)["origen"]["canal"], "local")

    def test_entrada_incorrecta(self):
        self.assertEqual(self.enviar(canal="automatico").status_code, 400)
        self.assertEqual(self.enviar(ruc="20145496171").status_code, 400)
