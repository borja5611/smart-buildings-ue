#!/usr/bin/env python3
"""Cuánto oscila cada política: cambios bruscos, alternancia de frío y calor y arranques.

Recorre los episodios de los 30 escenarios del kit (data/raw y, para v2 y sus variantes,
data/raw_v2) y escribe results/metrics/oscilacion.csv. No simula.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sbue.dataset import Episode
from sbue.jobs import SCENARIOS
from sbue.paths import DATA_RAW, DATA_RAW_V2, METRICS

BRUSCO_C = 2.0  # cambio en 5 minutos que una persona nota


def medir(ep: Episode) -> dict:
    d, marcha = ep.dist[:-1], ep.disc[:, :ep.om.K].astype(int)
    confort = ep.now == 1
    return {
        "building": ep.building, "weather": ep.weather, "station": ep.station, "policy": ep.policy,
        "bruscos_pct": 100 * (np.abs(np.diff(ep.temp, axis=0)) > BRUSCO_C).mean(),
        # De un paso al siguiente, la zona cruza la banda entera.
        "cruces_pct": 100 * ((d[1:] * d[:-1]) < 0).mean(),
        "recalentando_pct": 100 * (ep.reheat_cmd > 0.5).mean(),
        "cambios_marcha_dia": np.abs(np.diff(marcha, axis=0)).sum() / ep.om.K / (ep.steps / 288),
        # Solo con gente: zonas a más de 0,5 °C de la banda de confort.
        "fuera_confort_pct": 100 * (np.abs(d[confort]) > 0.5).mean()}


def main() -> int:
    carpetas = [c for raiz in (DATA_RAW, DATA_RAW_V2) for b, w in SCENARIOS
                for c in sorted((raiz / b / w).glob("*")) if (c / "meta.json").exists()]
    df = pd.DataFrame([medir(Episode(c)) for c in carpetas]).sort_values(
        ["building", "weather", "policy"])
    df.to_csv(METRICS / "oscilacion.csv", index=False, lineterminator="\n", float_format="%.4f")
    print(df.groupby("policy").mean(numeric_only=True).round(2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
