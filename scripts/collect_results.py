#!/usr/bin/env python3
"""Reúne resultados de evaluate.py en runs.csv o calcula velocidad.csv (solo lee).

    python scripts/collect_results.py --results-dir smart_buildings/results/smoke --label smoke
    python scripts/collect_results.py --speed
"""

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sbue.paths import METRICS, RESULTS
from sbue.registry import fila_de_summary, read_csv, registrar_runs, tabla_velocidad, write_csv


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results-dir")
    ap.add_argument("--label", help="nombre de la copia en results/kit_runs/")
    ap.add_argument("--note", default="", help="texto para la columna observaciones")
    ap.add_argument("--speed", action="store_true", help="calcula velocidad.csv")
    args = ap.parse_args()
    if not args.speed and not args.results_dir:
        ap.error("indica --results-dir o --speed")

    if args.speed:
        filas = tabla_velocidad(read_csv(METRICS / "short_compare.csv"))
        write_csv(METRICS / "velocidad.csv", filas)
        for f in filas:
            print(f"{f['edificio']}: {f['s_paso']:.4f} s/paso · {f['ram_pico_mb']} MB")

    if args.results_dir:
        base = ROOT / args.results_dir
        rutas = sorted(base.glob("*/*/*/summary.json"))
        if not rutas:
            print(f"No hay summary.json en {base}")
            return 1
        rel = Path(args.results_dir).as_posix().rstrip("/")
        nuevas, cambiadas = registrar_runs(
            METRICS / "runs.csv", [fila_de_summary(r, rel, args.note) for r in rutas])
        destino = RESULTS / "kit_runs" / (args.label or base.name)
        for r in rutas:
            d = destino.joinpath(*r.parts[-4:-1])
            d.mkdir(parents=True, exist_ok=True)
            for nombre in ("summary.json", "overview.png", "rewards.png"):
                if (r.parent / nombre).exists():
                    shutil.copy2(r.parent / nombre, d / nombre)
        print(f"runs.csv: {nuevas} filas nuevas, {cambiadas} actualizadas · copia en {destino}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
