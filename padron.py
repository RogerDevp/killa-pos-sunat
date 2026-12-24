"""Índice por bloques del padrón reducido. Reconstrucción sin servicios de terceros."""

from bisect import bisect_right
from collections import Counter
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json
import re

NACIONAL = Path(__file__).parent / "datos" / "juridicas.zip"
ARCHIVO = NACIONAL if NACIONAL.is_file() else NACIONAL.with_name("muestra.zip")
URL = "https://www2.sunat.gob.pe/padron_reducido_ruc.zip"


def valido(ruc):
    if not isinstance(ruc, str) or not re.fullmatch(r"20[0-9]{9}", ruc):
        return False
    suma = sum(int(n) * w for n, w in zip(ruc, [5, 4, 3, 2, 7, 6, 5, 4, 3, 2]))
    return (11 - suma % 11) % 10 == int(ruc[-1])


@lru_cache(maxsize=1)
def indice():
    with ZipFile(ARCHIVO) as z:
        return sorted(n for n in z.namelist() if n.isdigit()), json.loads(
            z.read("meta.json")
        )


@lru_cache(maxsize=16)
def bloque(nombre):
    with ZipFile(ARCHIVO) as z:
        return {
            linea[:11]: linea[12:].split("|")
            for linea in z.read(nombre).decode().split("\n")
            if linea
        }


def buscar(ruc):
    if not valido(ruc):
        raise ValueError("Se requiere un RUC válido de 11 dígitos que empiece con 20.")
    claves = indice()[0]
    pos = bisect_right(claves, ruc) - 1
    fila = bloque(claves[pos]).get(ruc) if pos >= 0 else None
    if not fila:
        if indice()[1].get("muestra"):
            raise ValueError(
                "El RUC no está en la muestra. Prueba uno de los ejemplos o instala el padrón completo."
            )
        raise ValueError(
            "El RUC no figura en el corte local. Comprueba el número o actualiza el padrón."
        )
    return dict(
        ruc=ruc, nombre=fila[0], estado=fila[1], condicion=fila[2], ubigeo=fila[3]
    )


def construir(origen, fecha):
    filas = []
    estados, puno, provincias = Counter(), Counter(), Counter()
    with ZipFile(origen) as z, z.open("padron_reducido_ruc.txt") as f:
        for linea in f:
            if not linea.startswith(b"20"):
                continue
            campos = (
                linea.replace(b"\\| ", b"/ ").decode("cp1252", "replace").split("|", 5)
            )
            if len(campos) != 6 or len(campos[0]) != 11:
                raise ValueError("Formato del padrón inesperado")
            ruc, nombre, estado, condicion, geo, _ = campos
            estados[estado] += 1
            if geo.startswith("21"):
                puno[estado] += 1
                provincias[geo[:4]] += 1
            filas.append("|".join(campos[:5]).encode())
    if not filas:
        raise ValueError("Padrón vacío")
    filas.sort()
    meta = dict(
        fecha=fecha,
        registros=len(filas),
        estados=estados,
        puno=puno,
        provincias=provincias,
        fuente=URL,
    )
    print(meta)
    tmp = NACIONAL.with_suffix(".tmp")
    with ZipFile(tmp, "w", ZIP_DEFLATED, compresslevel=7) as z:
        z.writestr("meta.json", json.dumps(meta))
        for i in range(0, len(filas), 4096):
            z.writestr(filas[i][:11].decode(), b"\n".join(filas[i : i + 4096]))
    tmp.replace(NACIONAL)


if __name__ == "__main__":
    import argparse
    from datetime import date

    p = argparse.ArgumentParser(description="Actualizar índice local de RUC 20")
    p.add_argument("zip", help=URL)
    p.add_argument("corte", type=date.fromisoformat, help="AAAA-MM-DD")
    args = p.parse_args()
    construir(args.zip, str(args.corte))
