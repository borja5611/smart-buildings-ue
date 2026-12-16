#!/usr/bin/env python3
"""Puntuación de cada episodio de 30 días, con su reparto en confort, energía y carbono.

Lee los episodios registrados y escribe results/metrics/puntuaciones.csv. No simula.
La columna `conjunto` separa lo que no se debe mezclar: `kit` (los 30 escenarios con el
simulador actual), `nuevo` (edificios y climas de M4) y `octubre` (simulador antiguo).
v2 y sus variantes (M5 y M6) van en `kit` o en `nuevo` según el escenario.
"""

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sbue.dataset import split_of
from sbue.jobs import FULL_STEPS, NEW_TEST, NEW_TRAIN, SCENARIOS
from sbue.paths import DATA_RAW, DATA_RAW_EXT, DATA_RAW_OCT, DATA_RAW_V2, METRICS

PESOS = {"confort": ("normalized_productivity_regret", -0.6),
         "energia": ("normalized_energy_cost", 0.2),
         "carbono": ("normalized_carbon_emission", 0.2)}


def main() -> int:
    publicado = json.loads((ROOT / "baseline_returns.json").read_text(encoding="utf-8"))
    filas = []
    for conjunto, raiz in (("kit", DATA_RAW), ("nuevo", DATA_RAW_EXT), ("octubre", DATA_RAW_OCT),
                           ("v2", DATA_RAW_V2)):
        for ruta in sorted(raiz.glob("*/*/*/meta.json")):
            m = json.loads(ruta.read_text(encoding="utf-8"))
            if m["steps"] != FULL_STEPS:
                continue
            t = pd.read_parquet(ruta.parent / "tracker.parquet",
                                columns=["reward", *(c for c, _ in PESOS.values())])
            partes = {k: peso * t[c].mean() for k, (c, peso) in PESOS.items()}
            total = -t["reward"].mean()
            if abs(sum(partes.values()) - total) > 1e-3:
                raise ValueError(f"El reparto no suma el total en {ruta.parent}")
            b, w, p = m["building"], m["weather"], m["policy"]
            ref = publicado.get(f"{b}/{w}", {}).get(p)
            grupo = conjunto if conjunto != "v2" else "kit" if (b, w) in SCENARIOS else "nuevo"
            filas.append({"conjunto": grupo, "edificio": b, "clima": w,
                          "estacion": w.split("_")[0], "politica": p, "papel": split_of(b, w.split("_")[0]),
                          "edificio_nuevo": b in NEW_TRAIN or b in NEW_TEST,
                          "puntuacion": total, **partes,
                          "publicada": abs(ref) / FULL_STEPS if ref is not None else None})
    df = pd.DataFrame(filas).sort_values(["conjunto", "edificio", "clima", "politica"])
    df.to_csv(METRICS / "puntuaciones.csv", index=False, lineterminator="\n")
    print(df.groupby(["conjunto", "politica"])["puntuacion"].agg(["size", "mean", "max"]).round(5))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
