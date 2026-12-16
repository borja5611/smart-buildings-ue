#!/usr/bin/env python3
"""Compara v1 y v2 con las baselines a partir de puntuaciones.csv. No simula.

- v1_vs_baselines.csv: media, peor caso y puntuación por estación, edificio y escenario.
- comparacion_pareada.csv: diferencia escenario a escenario con su intervalo del 95 %
  (bootstrap de 10.000 repeticiones, el mismo cálculo que el cierre de M5).
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sbue.paths import METRICS

BASELINES = ["pid_water", "fixed_setpoint", "pid", "bang_bang"]


def pareada(a: np.ndarray, b: np.ndarray) -> dict:
    d = a - b
    rng = np.random.default_rng(42)
    ic = np.percentile(d[rng.integers(0, len(d), (10_000, len(d)))].mean(1), [2.5, 97.5])
    return {"n": len(d), "media": a.mean(), "media_rival": b.mean(), "diferencia": d.mean(),
            "ic95_bajo": ic[0], "ic95_alto": ic[1], "gana_en": int((d < 0).sum())}


def main() -> int:
    d = pd.read_csv(METRICS / "puntuaciones.csv")
    resumen, pares = [], []
    for conjunto, cols in (("kit", ["v2", "v1", *BASELINES]), ("nuevo", ["v2", "v1", "pid_water"])):
        s = d[(d["conjunto"] == conjunto) & d["politica"].isin(cols)]
        w = s.pivot(index=["edificio", "clima", "papel", "estacion", "edificio_nuevo"], columns="politica",
                    values="puntuacion")[cols].reset_index()
        w["escenario"] = w["edificio"] + "/" + w["clima"]

        def fila(ambito, grupo, n, valores):
            resumen.append({"conjunto": conjunto, "ambito": ambito, "grupo": grupo, "n": n,
                            **valores[cols]})

        fila("media", "todos", len(w), w[cols].mean())
        fila("peor caso", "todos", len(w), w[cols].max())
        for ambito, col in (("papel", "papel"), ("estación", "estacion"), ("edificio", "edificio"),
                            ("escenario", "escenario")):
            for g, x in w.groupby(col):
                fila(ambito, g, len(x), x[cols].mean())
        grupos = [("todos", w), ("test", w[w["papel"] == "test"])]
        if conjunto == "nuevo":
            grupos.append(("edificios nuevos", w[w["edificio_nuevo"]]))
        for papel, x in grupos:
            for p in ("v1", "v2"):
                for rival in [c for c in cols if c != p and not (p == "v1" and c == "v2")]:
                    pares.append({"conjunto": conjunto, "grupo": papel, "politica": p,
                                  "frente_a": rival, **pareada(x[p].to_numpy(), x[rival].to_numpy())})
    pd.DataFrame(resumen).to_csv(METRICS / "v1_vs_baselines.csv", index=False,
                                 lineterminator="\n", float_format="%.5f")
    p = pd.DataFrame(pares)
    p.to_csv(METRICS / "comparacion_pareada.csv", index=False, lineterminator="\n",
             float_format="%.5f")
    print(pd.DataFrame(resumen).query("ambito != 'escenario'").round(4).to_string(index=False))
    print(p.round(4).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
