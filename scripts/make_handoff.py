#!/usr/bin/env python3
"""Muestras que caben en git, para que P4 y P5 trabajen sin el dataset completo. No simula.

- data/sample/p4_trainval.parquet: 300.000 filas de los cinco edificios de entrenamiento.
- data/sample/p5_test.parquet: 100.000 filas de building_train_7. Solo para el final.
- data/sample/firma_termica.parquet: la tabla de zonas completa (323 zonas).

Las dos primeras ya llevan los retardos. Se hacen a partir de data/processed.
"""

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sbue.dataset import write_row_sample
from sbue.paths import DATA_PROCESSED, DATA_SAMPLE


def main() -> int:
    tabla = DATA_PROCESSED / "zona_paso.parquet"
    for nombre, filas, parte in (("p4_trainval", 300_000, "trainval"), ("p5_test", 100_000, "test")):
        destino = DATA_SAMPLE / f"{nombre}.parquet"
        n = write_row_sample(tabla, destino, filas, filtro=parte, con_retardos=True)
        print(f"{destino.relative_to(ROOT)}: {n:,} filas, {destino.stat().st_size / 1024**2:.1f} MB")
    shutil.copyfile(DATA_PROCESSED / "zona_estatica.parquet", DATA_SAMPLE / "firma_termica.parquet")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
