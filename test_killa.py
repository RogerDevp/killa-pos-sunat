"""Pruebas reproducibles en base efímera. Ningún caso se conecta a SUNAT."""

import base64
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
from lxml import etree
import app as k
import padron
import sunat

RUC = "20145496170"
PEDIDO = dict(
    clave="prueba-01",
    items={"AU01": 1, "PE01": 2, "AC01": 1},
    tipo="Factura",
    ruc=RUC,
    pago="Tarjeta",
)


def soap_cdr():
    ruta = k.ROOT / "evidencias" / "R-20123456789-01-F001-1.zip"
    return (
        b"<Envelope><applicationResponse>"
        + base64.b64encode(ruta.read_bytes())
        + b"</applicationResponse></Envelope>"
    )


class Pruebas(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.old = k.DB
        k.DB = Path(tmp.name) / "pruebas.sqlite"
        k.iniciar()
        self.c = k.app.test_client()

    def tearDown(self):
        k.DB = self.old

    def stock(self):
        return self.c.get("/api/caja").json["productos"][0]["stock"]

    def test_consulta_universidad(self):
        self.assertEqual(padron.buscar(RUC)["ubigeo"], "210101")

    def test_ruc_invalido(self):
        for ruc in ("20145496171", "***********", "10123456789", "", None):
            self.assertFalse(padron.valido(ruc))

    def test_padron_inactivo(self):
        with patch.object(padron, "buscar", return_value=dict(estado="BAJA DE OFICIO")):
            self.assertEqual(self.c.post("/api/ventas", json=PEDIDO).status_code, 400)
        self.assertEqual(self.stock(), 45)

    def test_igv(self):
        v = k.registrar(PEDIDO)
        self.assertEqual((v["total"], v["base"], v["igv"]), (39600, 33560, 6040))

    def test_stock_insuficiente_revierte_todo(self):
        with self.assertRaises(ValueError):
            k.registrar(dict(PEDIDO, items={"AU01": 2, "AC01": 999}))
        self.assertEqual(self.stock(), 45)

    def test_cantidad_invalida(self):
        for q in (-2, 0, True, 1.5, "1"):
            with self.assertRaises(ValueError):
                k.registrar(dict(PEDIDO, items={"AU01": q}))

    def test_duplicado(self):
        self.assertEqual(k.registrar(PEDIDO), k.registrar(PEDIDO))
        self.assertEqual(self.stock(), 44)

    def test_clave_reusada_con_cambios(self):
        k.registrar(PEDIDO)
        with self.assertRaises(ValueError):
            k.registrar(dict(PEDIDO, pago="Yape"))

    def test_concurrencia(self):
        def comprar(i):
            try:
                return k.registrar(
                    dict(
                        PEDIDO, tipo="Ticket", clave=f"compra-{i:02}", items={"AU01": 1}
                    )
                )["numero"]
            except ValueError:
                return None

        with ThreadPoolExecutor(max_workers=8) as pool:
            ids = list(pool.map(comprar, range(60)))
        self.assertEqual(ids.count(None), 15)
        self.assertEqual(len(set(ids) - {None}), 45)
        self.assertEqual(self.stock(), 0)

    def test_reposicion(self):
        self.c.post("/api/productos", json=dict(sku="AU01", ingreso=3))
        self.assertEqual(self.stock(), 48)

    def test_agregar_producto(self):
        p = dict(
            sku="Z1", nombre="Adaptador", categoria="Accesorios", precio=5300, stock=2
        )
        self.assertEqual(self.c.post("/api/productos", json=p).status_code, 200)
        self.assertEqual(self.c.post("/api/productos", json=p).status_code, 400)

    def test_ticket_interno(self):
        k.registrar(dict(PEDIDO, tipo="Ticket"))
        self.assertEqual(self.c.post("/api/ventas/1/enviar", json={}).status_code, 400)
        self.assertEqual(self.c.get("/api/ventas/1/xml").status_code, 404)

    def test_zip_y_firma(self):
        k.registrar(PEDIDO)
        with ZipFile(BytesIO(self.c.get("/api/ventas/1/zip").data)) as z:
            xml = z.read("20123456789-01-F001-1.xml")
        self.assertEqual(self.c.get("/api/ventas/1/xml").data, xml)
        sunat.XMLVerifier().verify(xml, x509_cert=k.FIRMA[1])
        self.assertEqual(
            etree.fromstring(xml).findtext(".//{*}PayableAmount"), "396.00"
        )

    def test_cdr_archivada(self):
        self.assertEqual(sunat.analizar(soap_cdr(), "F001-1")[0], "Aceptada")

    def test_cdr_otra_factura(self):
        with self.assertRaises(ValueError):
            sunat.analizar(soap_cdr(), "F001-99")

    def test_error_soap(self):
        with self.assertRaisesRegex(ValueError, "2335"):
            sunat.analizar(
                b"<Fault><faultcode>2335</faultcode><faultstring>XML</faultstring></Fault>",
                "F001-1",
            )

    def test_reintento_sin_duplicar(self):
        k.registrar(PEDIDO)
        with patch.object(
            sunat,
            "enviar",
            side_effect=[TimeoutError("sin red"), sunat.analizar(soap_cdr(), "F001-1")],
        ):
            for estado in ("Sin confirmar", "Aceptada"):
                self.assertEqual(
                    self.c.post("/api/ventas/1/enviar", json={}).json["estado"], estado
                )
            self.assertEqual(
                self.c.post("/api/ventas/1/enviar", json={}).status_code, 400
            )
        self.assertEqual(len(self.c.get("/api/ventas/1/intentos").json), 2)
        self.assertEqual(self.stock(), 44)

    def test_csv(self):
        k.registrar(PEDIDO)
        self.assertIn(b"335.60;60.40;396.00", self.c.get("/api/ventas.csv").data)

    def test_origen_externo(self):
        self.assertEqual(
            self.c.post(
                "/api/ventas", json=PEDIDO, headers={"Origin": "https://example.org"}
            ).status_code,
            403,
        )


if __name__ == "__main__":
    unittest.main()
