"""Pruebas reproducibles del servicio con el WSDL archivado y sin acceso a red."""

from pathlib import Path
import unittest
from unittest.mock import patch
import app
import sunat

WSDL = (Path(__file__).parent / "evidencias" / "billService.wsdl").read_bytes()


class ServicioBeta(unittest.TestCase):
    def test_contrato_oficial(self):
        c = sunat.contrato(WSDL)
        self.assertEqual(c["accion"], "urn:sendBill")
        self.assertIn("sendBill", c["operaciones"])

    def test_destino_inesperado(self):
        with self.assertRaises(ValueError):
            sunat.contrato(WSDL.replace(b"e-beta.", b"otro."))

    def test_accion_ausente(self):
        with self.assertRaises(ValueError):
            sunat.contrato(WSDL.replace(b"urn:sendBill", b""))

    def test_respuesta_invalida(self):
        with self.assertRaises(ValueError):
            sunat.contrato(b"<html>")

    @patch("sunat.requests.get")
    def test_consulta_sin_ventas(self, get):
        r = get.return_value.__enter__.return_value
        r.status_code = 200
        r.iter_content.return_value = [WSDL]
        resp = app.app.test_client().post("/api/sunat/comprobar", json={})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json["http"], 200)
        get.assert_called_once_with(
            sunat.BETA + "?wsdl", timeout=(5, 10), allow_redirects=False, stream=True
        )

    @patch("sunat.requests.get", side_effect=sunat.requests.Timeout())
    def test_tiempo_agotado(self, get):
        resp = app.app.test_client().post("/api/sunat/comprobar", json={})
        self.assertEqual(resp.status_code, 502)

    @patch("sunat.requests.post")
    def test_sobre_sendbill(self, post):
        from base64 import b64decode
        from io import BytesIO
        from zipfile import ZipFile
        from lxml import etree
        from test_killa import soap_cdr

        ruta = Path(__file__).parent / "evidencias"
        original = next(ruta.glob("*.xml"))
        post.return_value.content = soap_cdr()
        estado, _, cdr = sunat.enviar(original.stem, original.read_bytes())
        self.assertEqual(estado, "Aceptada")
        self.assertEqual(cdr, next(ruta.glob("R-*.zip")).read_bytes())
        self.assertEqual(post.call_args.args, (sunat.BETA,))
        peticion = post.call_args.kwargs
        self.assertEqual(peticion["headers"]["SOAPAction"], '"urn:sendBill"')
        xml = etree.fromstring(peticion["data"])
        op = xml.find("{*}Body/{http://service.sunat.gob.pe}sendBill")
        self.assertEqual(op.findtext("fileName"), original.stem + ".zip")
        with ZipFile(
            BytesIO(b64decode(op.findtext("contentFile"), validate=True))
        ) as z:
            self.assertEqual(z.read(original.name), original.read_bytes())

    def test_xml_de_respuesta_original(self):
        from zipfile import ZipFile
        from tempfile import TemporaryDirectory
        from shutil import copyfile

        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "datos.sqlite"
            copyfile(app.ROOT / "datos/ejemplo.sqlite", db)
            with patch.object(app, "DB", db):
                c = app.app.test_client()
                r = c.get("/api/ventas/1/cdr-xml")
                self.assertEqual(r.mimetype, "application/xml")
                with ZipFile(next((app.ROOT / "evidencias").glob("R-*.zip"))) as z:
                    self.assertEqual(
                        r.data,
                        z.read(
                            next(n for n in z.namelist() if n.lower().endswith(".xml"))
                        ),
                    )
                self.assertIn(b"<cbc:ReferenceID>F001-1</cbc:ReferenceID>", r.data)
                self.assertEqual(c.get("/api/ventas/2/cdr-xml").status_code, 404)

    def test_muestra_portatil(self):
        import padron

        padron.indice.cache_clear()
        padron.bloque.cache_clear()
        self.addCleanup(padron.indice.cache_clear)
        self.addCleanup(padron.bloque.cache_clear)
        with patch.object(padron, "ARCHIVO", app.ROOT / "datos/muestra.zip"):
            self.assertTrue(padron.indice()[1]["muestra"])
            self.assertEqual(padron.buscar("20145496170")["ubigeo"], "210101")
            with self.assertRaisesRegex(ValueError, "muestra"):
                padron.buscar("20999999990")
