#!/usr/bin/env python3
"""Construye las tablas Parquet del dataset a partir de los episodios (solo lee).

    python scripts/build_tables.py --raw data/raw_mini --out data/sample
    python scripts/build_tables.py --raw data/raw --out data/processed
    python scripts/build_tables.py --raw data/raw_ext --out data/processed/nuevos --sin-muestra
"""

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sbue.dataset import SAMPLE_ROWS, build_tables, write_row_sample
from sbue.paths import DATA_SAMPLE
from sbue.registry import iniciar_log

LIMITE_MB = 25


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sin-muestra", action="store_true", help="no toca data/sample")
    ap.add_argument("--log-dir")
    args = ap.parse_args()
    raw, out = ROOT / args.raw, ROOT / args.out
    iniciar_log(f"build_tables_{out.name}", args.log_dir)
    t0 = time.perf_counter()
    for k, v in build_tables(raw, out).items():
        print(f"{k}: {v:,}")
    if args.sin_muestra:
        print(f"Terminado en {time.perf_counter() - t0:.0f} s")
        return 0

    # La muestra de filas se versiona en data/sample/, venga del mini o del completo.
    muestra = DATA_SAMPLE / "zona_paso_muestra.parquet"
    muestra.parent.mkdir(parents=True, exist_ok=True)
    for n in (SAMPLE_ROWS, SAMPLE_ROWS // 2):
        filas = write_row_sample(out / "zona_paso.parquet", muestra, n)
        mb = muestra.stat().st_size / 1024**2
        print(f"zona_paso_muestra: {filas:,} filas, {mb:.1f} MB")
        if mb < LIMITE_MB:
            break
    for f in sorted({*out.glob("*.parquet"), *muestra.parent.glob("*.parquet")}):
        print(f"{f.relative_to(ROOT).as_posix()}: {f.stat().st_size / 1024**2:.1f} MB")
    print(f"Terminado en {time.perf_counter() - t0:.0f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
