"""Representaciones impresas de ventas guardadas, sin acceso a red."""

from io import BytesIO
from datetime import datetime
from decimal import Decimal
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.lib.utils import simpleSplit
from sunat import EMISOR, EMPRESA

AZUL = "#142941"
GRIS = "#4d6278"
VERDE = "#006e60"
FONDO = "#eff4f8"
MENTA = "#dcf5ee"
BLANCO = "#ffffff"


def soles(c):
    return f"{Decimal(c) / 100:,.2f}".replace(",", " ").replace(".", ",")


class Papel:
    def __init__(self, v, medidas):
        self.b = BytesIO()
        self.w, self.h = medidas
        self.c = Canvas(self.b, pagesize=medidas, pageCompression=1)
        self.c.setTitle("Killa POS | " + v["tipo"] + " " + v["numero"])
        self.c.setAuthor("Killa POS")

    def texto(
        self, x, y, t, n=11, color=AZUL, negrita=False, alinear="izq", ancho=None
    ):
        t = " ".join(str(t).split())
        fuente = "Helvetica-Bold" if negrita else "Helvetica"
        if ancho:
            n = min(n, n * ancho / max(1, stringWidth(t, fuente, n)))
        self.c.setFont(fuente, n)
        self.c.setFillColor(HexColor(color))
        {
            "izq": self.c.drawString,
            "der": self.c.drawRightString,
            "centro": self.c.drawCentredString,
        }[alinear](x, self.h - y, t)

    def caja(self, x, y, w, h, color, r=7):
        self.c.setFillColor(HexColor(color))
        self.c.roundRect(x, self.h - y - h, w, h, r, fill=1, stroke=0)

    def linea(self, x, y, w, color="#d1dbe5", guion=False):
        self.c.setStrokeColor(HexColor(color))
        self.c.setLineWidth(0.65)
        self.c.setDash([3, 2] if guion else [])
        self.c.line(x, self.h - y, x + w, self.h - y)

    def logo(self, x, y):
        self.caja(x, y, 38, 38, "#60e4c7", 10)
        for a, b, r, color in [
            (18, 19, 12, AZUL),
            (23, 14, 11, "#60e4c7"),
            (27, 11, 2.6, AZUL),
        ]:
            self.c.setFillColor(HexColor(color))
            self.c.circle(x + a, self.h - y - b, r, fill=1, stroke=0)

    def terminar(self):
        self.c.save()
        return self.b.getvalue()


def datos(v):
    fecha = datetime.fromisoformat(v["fecha"]).strftime("%d/%m/%Y   %H:%M")
    c = v["cliente"]
    return (
        fecha,
        c["nombre"] if c else "Consumidor final",
        ("RUC " + c["ruc"]) if c else "Venta de mostrador",
    )


def estado(v):
    if not v["cliente"]:
        return "Ticket interno"
    return (
        "SUNAT Beta  /  "
        + v["estado"]
        + ("  /  Código 0" if v["estado"] == "Aceptada" and v["cdr"] else "")
    )


def rollo(v):
    f, nombre, ruc = datos(v)
    ancho = 80 * mm
    centro = ancho / 2
    fin = ancho - 13
    largo = ancho - 26

    def dividir(t):
        return simpleSplit(" ".join(t.split()), "Helvetica-Bold", 9, largo)

    cliente = dividir(nombre)
    items = [(dividir(i["nombre"]), i) for i in v["lineas"]]
    h = 281 + 11 * len(cliente) + sum(len(d) * 11 + 20 for d, i in items)
    p = Papel(v, (ancho, h))

    def medio(y, t, n=9, b=False):
        p.texto(centro, y, t, n, "#101010", b, "centro", largo)

    def fila(y, a, b, n=9, strong=False):
        p.texto(13, y, a, n, "#101010", strong, ancho=largo * 0.60)
        p.texto(fin, y, b, n, "#101010", strong, "der", largo * 0.38)

    def linea(y):
        p.linea(13, y, largo, "#343434", True)

    medio(28, "Killa POS", 17, True)
    medio(43, EMPRESA, 8.5, True)
    medio(56, "RUC " + EMISOR + "   /   Puno, Perú", 8.5)
    linea(66)
    medio(
        83,
        ("FACTURA DE PRUEBA" if v["cliente"] else "TICKET DE VENTA")
        + "   "
        + v["numero"],
        10,
        True,
    )
    medio(98, f + "    /    " + v["pago"])
    linea(108)
    y = 123
    for t in cliente:
        medio(y, t, 9, True)
        y += 11
    medio(y, ruc, 8.5)
    linea(y + 9)
    fila(y + 23, "ARTÍCULO", "S/", 8.5, True)
    y += 39
    for partes, i in items:
        for t in partes:
            p.texto(13, y, t, 9, "#101010", True, ancho=largo)
            y += 11
        fila(y + 1, f"{i['cantidad']}  x  {soles(i['precio'])}", soles(i["total"]))
        y += 20
    linea(y - 8)
    fila(y + 7, "Valor de venta", soles(v["base"]))
    fila(y + 21, "IGV (18 %)", soles(v["igv"]))
    fila(y + 43, "TOTAL  S/", soles(v["total"]), 13, True)
    linea(y + 54)
    medio(y + 70, estado(v), 9, True)
    medio(y + 86, "Práctica sin valor tributario", 8.5)
    medio(y + 101, "Gracias por su compra", 9, True)
    return p.terminar()


def hoja(v):
    p = Papel(v, A4)
    f, nombre, ruc = datos(v)
    nombres = simpleSplit(" ".join(nombre.split()), "Helvetica-Bold", 12, 492)
    bloques = []
    lineas = []
    y = 274 + len(nombres) * 15
    for item in v["lineas"]:
        detalle = simpleSplit(
            " ".join(item["nombre"].split()), "Helvetica-Bold", 11, 205
        )
        alto = max(42, 26 + 14 * len(detalle))
        if y + alto > 548:
            bloques.append(lineas)
            y = 274 + len(nombres) * 15
            lineas = []
        lineas.append((item, detalle, alto))
        y += alto
    bloques.append(lineas)
    for pagina, filas in enumerate(bloques, 1):
        p.caja(0, 0, p.w, 8, VERDE, 0)
        p.logo(35, 40)
        p.texto(84, 67, "Killa POS", 24, AZUL, True)
        p.texto(36, 102, EMPRESA, 11, AZUL, True)
        p.texto(36, 119, "Av. de Prueba 123, Puno, Perú", 10, GRIS)
        p.caja(334, 33, 226, 96, AZUL)
        p.texto(447, 57, "RUC " + EMISOR, 11, BLANCO, True, "centro")
        p.texto(
            447,
            79,
            "FACTURA ELECTRÓNICA" if v["cliente"] else "TICKET DE VENTA",
            13,
            "#82edd3",
            True,
            "centro",
        )
        p.texto(447, 111, v["numero"], 22, BLANCO, True, "centro")
        p.caja(35, 150, 525, 54 + 15 * len(nombres), FONDO)
        p.texto(50, 169, "CLIENTE", 9, GRIS, True)
        for n, t in enumerate(nombres):
            p.texto(50, 187 + n * 15, t, 12, AZUL, True, ancho=493)
        y = 187 + 15 * len(nombres)
        p.texto(50, y + 1, ruc, 10, GRIS)
        p.texto(36, y + 39, f, 11, AZUL, True)
        p.texto(283, y + 39, "Contado   /   " + v["pago"], 11, AZUL, True, "centro")
        p.texto(559, y + 39, "Soles (PEN)", 11, AZUL, True, "der")
        y += 55
        p.caja(35, y, 525, 32, VERDE, 5)
        for x, tx in [
            (46, "Producto"),
            (308, "Cant."),
            (411, "P. unitario"),
            (544, "Importe (S/)"),
        ]:
            p.texto(x, y + 21, tx, 11, BLANCO, True, "izq" if x == 46 else "der")
        y += 32
        for i, partes, alto in filas:
            for j, t in enumerate(partes):
                p.texto(46, y + 17 + 14 * j, t, 11, AZUL, True, ancho=206)
            p.texto(46, y + alto - 9, i["sku"], 9, GRIS)
            for x, tx in [
                (308, i["cantidad"]),
                (411, soles(i["precio"])),
                (544, soles(i["total"])),
            ]:
                p.texto(
                    x, y + 23, tx, 11, AZUL, x == 544, "der", 106 if x == 544 else 86
                )
            y += alto
            p.linea(35, y, 525)
        if pagina == len(bloques):
            y += 23
            p.texto(36, y + 12, "DETALLE DE LA VENTA", 9, GRIS, True)
            unidades = sum(i["cantidad"] for i in v["lineas"])
            lineas = len(v["lineas"])
            detalle = f"{unidades} {'unidad' if unidades == 1 else 'unidades'} en {lineas} {'línea' if lineas == 1 else 'líneas'}"
            p.texto(36, y + 34, detalle, 11, AZUL, True, ancho=235)
            p.texto(36, y + 53, "Precios con IGV incluido", 10, GRIS)
            for j, (t, k) in enumerate(
                [("Valor de venta", "base"), ("IGV (18 %)", "igv")]
            ):
                p.texto(303, y + 12 + j * 24, t, 11, GRIS)
                p.texto(544, y + 12 + j * 24, soles(v[k]), 12, AZUL, True, "der")
            p.caja(288, y + 51, 272, 44, AZUL)
            p.texto(302, y + 79, "TOTAL S/", 13, BLANCO, True)
            p.texto(544, y + 79, soles(v["total"]), 18, BLANCO, True, "der", 150)
            y = max(631, y + 115)
            ok = v["estado"] == "Aceptada"
            p.caja(35, y, 525, 70, MENTA if ok else FONDO)
            p.texto(50, y + 26, estado(v), 14, VERDE if ok else AZUL, True)
            extra = (
                "Archivo de la constancia    R-"
                + EMISOR
                + "-01-"
                + v["numero"]
                + ".zip"
                if v["cdr"]
                else (
                    "Consulte el estado del envío en Facturación."
                    if v["cliente"]
                    else "Registro interno de la caja."
                )
            )
            p.texto(50, y + 49, extra, 10.5, AZUL)
        else:
            p.texto(36, 712, "El detalle continúa en la página siguiente.", 11, GRIS)
        p.linea(35, 771, 525)
        p.texto(36, 792, "Operación de práctica sin valor tributario", 11, AZUL, True)
        p.texto(36, 810, "Killa POS    /    Puno, Perú", 10, GRIS)
        p.texto(559, 798, f"{pagina} / {len(bloques)}", 11, GRIS, True, "der")
        p.c.showPage()
    return p.terminar()
