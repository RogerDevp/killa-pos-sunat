"""Auditoría local por bloques: no usa Internet ni modifica la base de ventas."""

import argparse
import csv
import json
import statistics
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from zipfile import ZipFile
import padron


def procesar(claves):
    resumen = Counter()
    with ZipFile(padron.ARCHIVO) as z:
        for key in claves:
            for linea in z.read(key).decode().split("\n"):
                ruc, _, estado, condicion, ubigeo = linea.split("|")
                resumen["total"] += 1
                if not padron.valido(ruc):
                    resumen["invalidos"] += 1
                if ubigeo.startswith("21"):
                    resumen["puno"] += 1
                    resumen["puno_" + estado] += 1
                    if estado == "ACTIVO" and condicion == "HABIDO":
                        resumen["habilitados_puno"] += 1
    return resumen


def ejecutar(n, claves):
    t = time.perf_counter()
    # Se mide también el coste de crear y cerrar los procesos.
    with ProcessPoolExecutor(max_workers=n) as pool:
        total = sum(pool.map(procesar, [claves[i::n] for i in range(n)]), Counter())
    return total, time.perf_counter() - t


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--salida", type=Path, default=Path("medicion"))
    p.add_argument("--repeticiones", type=int, default=3)
    args = p.parse_args()
    args.salida.mkdir(exist_ok=True, parents=True)
    claves, meta = padron.indice()
    tiempos = {1: [], 2: [], 4: []}
    base = None
    with (args.salida / "tiempos.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["ronda", "procesos", "segundos", "registros"])
        for r in range(args.repeticiones):
            for n in ([1, 2, 4], [2, 4, 1], [4, 1, 2])[r % 3]:
                total, s = ejecutar(n, claves)
                if base is None:
                    base = total
                if total != base or total["total"] != meta["registros"]:
                    raise RuntimeError("Resultados divergentes")
                tiempos[n].append(s)
                w.writerow([r + 1, n, round(s, 6), total["total"]])
                print(f"Ronda {r + 1} | {n} procesos | {s:.3f} s", flush=True)
    medianas = {n: statistics.median(t) for n, t in tiempos.items()}
    resultado = dict(
        corte=meta["fecha"],
        conteo=base,
        mediana=medianas,
        aceleracion={n: medianas[1] / v for n, v in medianas.items()},
    )
    (args.salida / "resultado.json").write_text(
        json.dumps(resultado, indent=2), encoding="utf8"
    )
    print(resultado)
