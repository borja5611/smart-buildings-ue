"""Prueba corta de la política v2 en el simulador, frente a v1 y pid_water.

v1 y pid_water no se vuelven a simular: se usan los mismos pasos de sus episodios ya
grabados en data/raw, que son el mismo escenario desde el mismo estado inicial.

Uso: python scripts/try_v2.py                 (3 escenarios, 7 días cada uno)
     python scripts/try_v2.py --scenario building_train_4/denver_2 --steps 8640
"""

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sbue.jobs import THREAD_ENV  # noqa: E402

for _k, _v in THREAD_ENV.items():
    os.environ.setdefault(_k, _v)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from sbue.kitenv import parse_scenario  # noqa: E402
from sbue.paths import DATA_RAW, METRICS, REPO_ROOT  # noqa: E402
from sbue.recorder import record_episode  # noqa: E402

ESCENARIOS = ("building_train_8/atlanta_1", "building_train_8/phoenix_4",
              "building_train_1/fairbanks_1")
SALIDA = REPO_ROOT / "data" / "raw_v2_prueba"


def puntos(carpeta: Path, pasos: int) -> dict:
    t = pd.read_parquet(carpeta / "tracker.parquet").iloc[:pasos]
    return {"puntuacion": abs(t.reward.sum()) / pasos,
            "confort": -0.6 * t.normalized_productivity_regret.mean(),
            "energia": 0.2 * t.normalized_energy_cost.mean(),
            "carbono": 0.2 * t.normalized_carbon_emission.mean()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scenario", nargs="*", default=list(ESCENARIOS))
    ap.add_argument("--steps", type=int, default=2016)
    a = ap.parse_args()
    filas = []
    for esc in a.scenario:
        b, w = parse_scenario(esc)
        print(f"Simulando v2 en {esc} ({a.steps} pasos)…", flush=True)
        info = record_episode(b, w, "v2", a.steps, SALIDA)
        for pol, base in (("v2", SALIDA), ("v1", DATA_RAW), ("pid_water", DATA_RAW)):
            filas.append({"escenario": esc, "politica": pol, "pasos": a.steps,
                          **puntos(base / b / w / pol, a.steps)})
        v2, v1, pw = (f["puntuacion"] for f in filas[-3:])
        print(f"  v2 {v2:.4f}   v1 {v1:.4f}   pid_water {pw:.4f}   "
              f"({info['seconds_per_step']:.3f} s/paso)  "
              f"{'v2 GANA' if v2 < min(v1, pw) else 'v2 NO gana'}", flush=True)
    d = pd.DataFrame(filas)
    d.to_csv(METRICS / "prueba_v2.csv", index=False, float_format="%.6f", lineterminator="\n")
    print("\n" + d.round(4).to_string(index=False))
    m = d.groupby("politica").puntuacion.mean()
    ok = int(np.argmin([m["v2"], m["v1"], m["pid_water"]])) == 0
    print(f"\nMedia: v2 {m['v2']:.4f} | v1 {m['v1']:.4f} | pid_water {m['pid_water']:.4f}"
          f"\nPRUEBA V2 {'OK' if ok else 'NO SUPERADA'}. Pega esta salida en el chat.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
