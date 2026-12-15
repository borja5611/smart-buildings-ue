#!/usr/bin/env python3
"""Cuánto oscila cada política: cambios bruscos, alternancia de frío y calor y arranques.

Recorre zona_paso.parquet y escribe results/metrics/oscilacion.csv. No simula.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sbue.dataset import iter_episodios
from sbue.paths import DATA_PROCESSED, METRICS

BRUSCO_C = 2.0  # cambio en 5 minutos que una persona nota


def main() -> int:
    cols = ["building", "weather", "station", "policy", "step", "vav_id", "ahu_id", "dT_next",
            "dist_to_band_c", "reheat_cmd_frac", "ahu_on_cmd"]
    filas = []
    for e in iter_episodios(DATA_PROCESSED / "zona_paso.parquet", cols):
        t = {c: e.pivot(index="step", columns="vav_id", values=c).to_numpy()
             for c in ("dT_next", "dist_to_band_c", "reheat_cmd_frac")}
        d = t["dist_to_band_c"]
        marcha = e.drop_duplicates(["step", "ahu_id"]).pivot(
            index="step", columns="ahu_id", values="ahu_on_cmd").to_numpy().astype(int)
        filas.append({
            **{c: str(e[c].iloc[0]) for c in ("building", "weather", "station", "policy")},
            "bruscos_pct": 100 * (np.abs(t["dT_next"]) > BRUSCO_C).mean(),
            # De un paso al siguiente, la zona cruza la banda entera.
            "cruces_pct": 100 * ((d[1:] * d[:-1]) < 0).mean(),
            "recalentando_pct": 100 * (t["reheat_cmd_frac"] > 0.5).mean(),
            "cambios_marcha_dia": np.abs(np.diff(marcha, axis=0)).sum() / marcha.shape[1] / (len(marcha) / 288)})
    df = pd.DataFrame(filas)
    df.to_csv(METRICS / "oscilacion.csv", index=False, lineterminator="\n", float_format="%.4f")
    print(df.groupby("policy").mean(numeric_only=True).round(2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
