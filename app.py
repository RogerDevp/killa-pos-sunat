"""Killa POS · aplicación local de prácticas para SUNAT Beta."""

import csv
import io
import json
import os
import re
import sys
import shutil
import sqlite3
import threading
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from flask import Flask, request, Response, jsonify, abort, send_from_directory
import consulta
import comprobantes
import padron
import sunat

ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get("KILLA_DB", ROOT / "datos" / "caja.sqlite"))
app = Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=65536, TRUSTED_HOSTS=["127.0.0.1", "localhost"])
DEMO = "--demo" in sys.argv
FIRMA = sunat.credencial()
ENVIO = threading.Lock()
CATALOGO = [
    ("AU01", "Audífonos Orbit", "Audio", 15900, 45, "headphones"),
    ("PE01", "Mouse inalámbrico", "Periféricos", 5900, 52, "mouse"),
    ("PE02", "Teclado mecánico", "Periféricos", 18900, 35, "keyboard"),
    ("AU02", "Parlante mini", "Audio", 8950, 43, "speaker"),
    ("AC01", "Hub USB-C 6 en 1", "Accesorios", 11900, 48, "hub"),
    ("AL01", "Disco SSD 1 TB", "Memoria", 32900, 32, "ssd"),
    ("PE03", "Cámara web HD", "Periféricos", 13900, 40, "cam"),
    ("AC02", "Cargador 30 W", "Accesorios", 6900, 54, "plug"),
    ("AL02", "Memoria USB 64 GB", "Memoria", 3450, 67, "usb"),
    ("AU03", "Micrófono Studio", "Audio", 21900, 39, "mic"),
    ("AC03", "Cable USB-C", "Accesorios", 2500, 80, "wire"),
    ("AL03", "Tarjeta SD 128 GB", "Memoria", 7990, 40, "sd"),
]
PAGOS = ["Efectivo", "Tarjeta", "Yape"]


@contextmanager
def conexion(write=False):
    db = sqlite3.connect(DB, timeout=12)
    db.row_factory = sqlite3.Row
    try:
        with db:
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db
    finally:
        db.close()


def iniciar():
    with conexion() as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript("""
        CREATE TABLE IF NOT EXISTS productos (
            sku TEXT PRIMARY KEY, nombre TEXT, categoria TEXT, precio INTEGER CHECK(precio>0),
            stock INTEGER CHECK(stock>=0), imagen TEXT);
        CREATE TABLE IF NOT EXISTS ventas (
            id INTEGER PRIMARY KEY, clave TEXT UNIQUE, numero TEXT UNIQUE, datos TEXT,
            estado TEXT, mensaje TEXT, xml BLOB, cdr BLOB);
        CREATE TABLE IF NOT EXISTS intentos (
            id INTEGER PRIMARY KEY, venta INTEGER, fecha TEXT, estado TEXT,
            mensaje TEXT, ms INTEGER);
        """)
        db.executemany("INSERT OR IGNORE INTO productos VALUES (?,?,?,?,?,?)", CATALOGO)
        db.execute(
            "UPDATE ventas SET estado='Sin confirmar', mensaje='Sesión interrumpida. Verifique antes de reenviar.' WHERE estado='Enviando'"
        )


def ahora():
    return datetime.now(sunat.LIMA).isoformat(timespec="seconds")


def entero(n, minimo=1, maximo=9999):
    if type(n) is not int or not minimo <= n <= maximo:
        raise ValueError(f"Se esperaba un entero entre {minimo} y {maximo}.")
    return n


def datos():
    contenido = request.get_json()
    if not isinstance(contenido, dict):
        raise ValueError("Se esperaba un objeto JSON.")
    return contenido


def ficha(row):
    if not row:
        raise ValueError("Venta inexistente.")
    return dict(
        json.loads(row["datos"]),
        id=row["id"],
        estado=row["estado"],
        mensaje=row["mensaje"],
        cdr=bool(row["con_cdr"]),
    )


CAMPOS = "SELECT id,datos,estado,mensaje,cdr IS NOT NULL con_cdr FROM ventas"


def leer(db, vid):
    return ficha(db.execute(CAMPOS + " WHERE id=?", (vid,)).fetchone())


def registrar(data, fecha=None):
    clave = data.get("clave")
    if not isinstance(clave, str) or not re.fullmatch("[a-zA-Z0-9-]{8,64}", clave):
        raise ValueError("Identificador de operación ausente o inválido.")
    pago = data.get("pago")
    factura = data.get("tipo") == "Factura"
    if pago not in PAGOS or data.get("tipo") not in ("Factura", "Ticket"):
        raise ValueError("Seleccione el documento y la forma de pago.")
    items = data.get("items")
    if not isinstance(items, dict) or not 1 <= len(items) <= 100:
        raise ValueError("Agregue entre 1 y 100 productos.")
    cliente = padron.buscar(data.get("ruc")) if factura else None
    if cliente and (cliente["estado"] != "ACTIVO" or cliente["condicion"] != "HABIDO"):
        raise ValueError("La práctica requiere un RUC activo y habido.")
    origen = consulta.procedencia(cliente, data.get("pase")) if factura else None
    with conexion(True) as db:
        previa = db.execute(CAMPOS + " WHERE clave=?", (clave,)).fetchone()
        if previa:
            venta = ficha(previa)
            if (
                pago != venta["pago"]
                or cliente != venta["cliente"]
                or origen != venta.get("origen", origen)
                or items != {x["sku"]: x["cantidad"] for x in venta["lineas"]}
            ):
                raise ValueError("La clave ya identifica otra operación.")
            return venta
        lineas = []
        for sku, cantidad in items.items():
            entero(cantidad)
            p = db.execute("SELECT * FROM productos WHERE sku=?", (sku,)).fetchone()
            if not p or p["stock"] < cantidad:
                raise ValueError(
                    f"Producto sin existencias suficientes: {sku}. Actualice la caja."
                )
            total = p["precio"] * cantidad
            base = (total * 100 + 59) // 118
            lineas.append(
                dict(
                    sku=sku,
                    nombre=p["nombre"],
                    cantidad=cantidad,
                    precio=p["precio"],
                    base=base,
                    igv=total - base,
                    total=total,
                )
            )
            db.execute(
                "UPDATE productos SET stock=stock-? WHERE sku=?", (cantidad, sku)
            )
        serie = "F001" if factura else "T001"
        seq = (
            db.execute(
                "SELECT COUNT(*) FROM ventas WHERE numero LIKE ?", (serie + "-%",)
            ).fetchone()[0]
            + 1
        )
        v = dict(
            numero=f"{serie}-{seq}",
            tipo=data["tipo"],
            pago=pago,
            fecha=fecha or ahora(),
            cliente=cliente,
            origen=origen,
            lineas=lineas,
        )
        for k in ("total", "base", "igv"):
            v[k] = sum(l[k] for l in lineas)
        xml = sunat.factura(v, FIRMA) if factura else None
        estado = "Pendiente" if factura else "Local"
        cur = db.execute(
            "INSERT INTO ventas(clave,numero,datos,estado,xml) VALUES (?,?,?,?,?)",
            (clave, v["numero"], json.dumps(v), estado, xml),
        )
        return leer(db, cur.lastrowid)


@app.before_request
def local():
    if request.method == "POST" and (
        not request.is_json
        or request.headers.get("Origin", request.host_url[:-1]) != request.host_url[:-1]
    ):
        abort(403)


@app.errorhandler(ValueError)
def invalido(error):
    return jsonify(error=str(error)), 400


@app.get("/")
def portada():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/caja")
def caja():
    with conexion() as db:
        return jsonify(
            productos=[
                dict(p) for p in db.execute("SELECT * FROM productos ORDER BY rowid")
            ],
            ventas=[ficha(v) for v in db.execute(CAMPOS + " ORDER BY id DESC")],
            padron=padron.indice()[1],
            hoy=ahora()[:10],
            demo=DEMO,
            portal=consulta.PORTAL,
            wsdl=sunat.BETA + "?wsdl",
        )


@app.post("/api/sunat/comprobar")
def comprobar_servicio():
    inicio = time.perf_counter()
    try:
        resultado = sunat.comprobar()
    except ValueError as exc:
        return jsonify(error=str(exc)), 502
    return jsonify(
        **resultado, ms=round((time.perf_counter() - inicio) * 1000), fecha=ahora()
    )


@app.get("/api/ruc/<ruc>")
def ruc(ruc):
    return jsonify(padron.buscar(ruc))


@app.post("/api/ruc/comparar")
def comparar():
    d = datos()
    return jsonify(
        consulta.comparar(d.get("ruc"), d.get("texto"), d.get("canal"), ahora())
    )


@app.post("/api/productos")
def producto():
    d = datos()
    sku = str(d.get("sku", "")).strip().upper()
    if not re.fullmatch("[A-Z0-9-]{2,14}", sku):
        raise ValueError("Código de 2 a 14 letras, números o guiones.")
    with conexion(True) as db:
        if "ingreso" in d:
            n = entero(d["ingreso"])
            if not db.execute(
                "UPDATE productos SET stock=stock+? WHERE sku=?", (n, sku)
            ).rowcount:
                raise ValueError("Código desconocido.")
        else:
            nombre = str(d.get("nombre", "")).strip()
            if not 2 <= len(nombre) <= 48 or not nombre.isprintable():
                raise ValueError("Nombre de 2 a 48 caracteres imprimibles.")
            if d.get("categoria") not in {p[2] for p in CATALOGO}:
                raise ValueError("Categoría desconocida.")
            try:
                db.execute(
                    "INSERT INTO productos VALUES(?,?,?,?,?,?)",
                    (
                        sku,
                        nombre,
                        d["categoria"],
                        entero(d.get("precio"), 1, 9999999),
                        entero(d.get("stock")),
                        "box",
                    ),
                )
            except sqlite3.IntegrityError:
                raise ValueError("Este código ya existe.")
    return jsonify(ok=True)


@app.post("/api/ventas")
def venta():
    return jsonify(registrar(datos()))


def nombre_archivo(v):
    return sunat.EMISOR + "-01-" + v["numero"]


@app.post("/api/ventas/<int:vid>/enviar")
def transmitir(vid):
    if not ENVIO.acquire(blocking=False):
        return jsonify(error="Hay otro envío en curso. Espere a que finalice."), 409
    try:
        with conexion(True) as db:
            v = leer(db, vid)
            if v["estado"] not in ("Pendiente", "Sin confirmar"):
                raise ValueError("Este documento no admite envío.")
            xml = db.execute("SELECT xml FROM ventas WHERE id=?", (vid,)).fetchone()[0]
            db.execute("UPDATE ventas SET estado='Enviando' WHERE id=?", (vid,))
        inicio = time.perf_counter()
        try:
            estado, mensaje, cdr = sunat.enviar(nombre_archivo(v), xml)
        except Exception as exc:
            estado, mensaje, cdr = "Sin confirmar", str(exc)[:450], None
        ms = round((time.perf_counter() - inicio) * 1000)
        with conexion(True) as db:
            db.execute(
                "UPDATE ventas SET estado=?,mensaje=?,cdr=? WHERE id=?",
                (estado, mensaje, cdr, vid),
            )
            db.execute(
                "INSERT INTO intentos(venta,fecha,estado,mensaje,ms) VALUES (?,?,?,?,?)",
                (vid, ahora(), estado, mensaje, ms),
            )
            return jsonify(leer(db, vid))
    finally:
        ENVIO.release()


@app.get("/api/ventas/<int:vid>/intentos")
def historial(vid):
    with conexion() as db:
        return jsonify(
            [
                dict(r)
                for r in db.execute(
                    "SELECT * FROM intentos WHERE venta=? ORDER BY id DESC", (vid,)
                )
            ]
        )


@app.get("/api/ventas/<int:vid>/pdf/<formato>")
def pdf_venta(vid, formato):
    formatos = {"a4": comprobantes.hoja, "80mm": comprobantes.rollo}
    if formato not in formatos:
        abort(404)
    with conexion() as db:
        v = leer(db, vid)
    nombre = f"{v['tipo']}_{v['numero']}_{formato}.pdf"
    return Response(
        formatos[formato](v),
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{nombre}"',
            "Cache-Control": "no-store",
        },
    )


@app.get("/api/ventas/<int:vid>/<formato>")
def archivo(vid, formato):
    with conexion() as db:
        v = leer(db, vid)
        row = db.execute("SELECT xml,cdr FROM ventas WHERE id=?", (vid,)).fetchone()
    if (
        not row["xml"]
        or formato not in ("xml", "zip", "cdr", "cdr-xml")
        or (formato in ("cdr", "cdr-xml") and not row["cdr"])
    ):
        abort(404)
    nombre = nombre_archivo(v)
    if formato == "cdr":
        contenido, filename = row["cdr"], "R-" + nombre + ".zip"
    elif formato == "cdr-xml":
        contenido, filename = sunat.xml_constancia(row["cdr"]), "R-" + nombre + ".xml"
    elif formato == "xml":
        contenido, filename = row["xml"], nombre + ".xml"
    else:
        contenido, filename = sunat.empaquetar(nombre, row["xml"]), nombre + ".zip"
    return Response(
        contenido,
        mimetype="application/xml"
        if formato in ("xml", "cdr-xml")
        else "application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/ventas.csv")
def exportar():
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(
        [
            "Documento",
            "Fecha",
            "RUC",
            "Pago",
            "Base PEN",
            "IGV PEN",
            "Total PEN",
            "Estado",
        ]
    )
    with conexion() as db:
        for row in db.execute(CAMPOS + " ORDER BY id"):
            v = ficha(row)
            writer.writerow(
                [
                    v["numero"],
                    v["fecha"],
                    (v["cliente"] or {}).get("ruc", ""),
                    v["pago"],
                    *(f"{v[k] / 100:.2f}" for k in ("base", "igv", "total")),
                    v["estado"],
                ]
            )
    return Response(
        "\ufeff" + buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=ventas.csv"},
    )


if __name__ == "__main__":
    if DEMO:
        DB = ROOT / "datos" / "demostracion.sqlite"
        if not DB.exists():
            shutil.copyfile(ROOT / "datos" / "ejemplo.sqlite", DB)
    iniciar()
    if "--abrir" in sys.argv:
        import webbrowser

        threading.Timer(1.1, lambda: webbrowser.open("http://127.0.0.1:5078")).start()
    app.run("127.0.0.1", port=5078, threaded=True, debug=False)
