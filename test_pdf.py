"""Verificación de las representaciones impresas con una caja temporal."""

import unittest
import tempfile
from pathlib import Path
import app
from test_killa import PEDIDO


class Comprobantes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(setattr, app, "DB", app.DB)
        app.DB = Path(tmp.name) / "caja.sqlite"
        app.iniciar()
        self.c = app.app.test_client()

    def test_factura_a4(self):
        app.registrar(PEDIDO)
        r = self.c.get("/api/ventas/1/pdf/a4")
        self.assertEqual(r.mimetype, "application/pdf")
        self.assertIn("Factura_F001-1_a4.pdf", r.headers["Content-Disposition"])
        self.assertTrue(r.data.startswith(b"%PDF-"))

    def test_ticket_en_rollo(self):
        app.registrar(dict(PEDIDO, tipo="Ticket"))
        r = self.c.get("/api/ventas/1/pdf/80mm")
        self.assertTrue(r.data.startswith(b"%PDF-"))
        self.assertIn("Ticket_T001-1_80mm.pdf", r.headers["Content-Disposition"])

    def test_formato_desconocido(self):
        app.registrar(PEDIDO)
        self.assertEqual(self.c.get("/api/ventas/1/pdf/carta").status_code, 404)

    def test_reimpresion_sin_cambios(self):
        app.registrar(PEDIDO)
        anterior = self.c.get("/api/caja").json
        for formato in ("80mm", "a4", "a4"):
            r = self.c.get(f"/api/ventas/1/pdf/{formato}")
            self.assertEqual(r.status_code, 200)
            self.assertIn("no-store", r.headers["Cache-Control"])
        self.assertEqual(anterior, self.c.get("/api/caja").json)
        self.assertEqual(self.c.get("/api/ventas/1/intentos").json, [])
