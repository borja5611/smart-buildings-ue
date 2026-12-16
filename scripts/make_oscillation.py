#!/usr/bin/env python3
"""Cuánto oscila cada política: cambios bruscos, alternancia de frío y calor y arranques.

Recorre los episodios de los 30 escenarios del kit (data/raw y, para v2 y sus variantes,
data/raw_v2) y escribe results/metrics/oscilacion.csv. También guarda tres días de una zona
con cada política en ejemplo_oscilacion.csv y el confort de v2 hora a hora en
v2_confort_por_hora.csv, para dibujarlos sin el dataset. No simula.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sbue.dataset import Episode
from sbue.jobs import NEW_SCENARIOS, SCENARIOS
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


def ejemplo(b="building_train_8", w="phoenix_4", vav="VAV_14", desde=216, dias=3) -> None:
    """Temperatura de una zona de lunes a miércoles (la simulación empieza un domingo a las 6:00)."""
    paso = slice(desde, desde + dias * 288)
    t = pd.DataFrame()
    for p, raiz in (("pid_water", DATA_RAW), ("v1", DATA_RAW), ("v2", DATA_RAW_V2)):
        ep = Episode(raiz / b / w / p)
        i = ep.om.zone_ids.index(vav)
        if t.empty:
            t["paso"] = np.arange(ep.steps)[paso]
            # `timestamp` es la hora al terminar el paso; la temperatura es la del principio.
            t["hora"] = pd.to_datetime(ep.timestamp[paso]) - pd.Timedelta(minutes=5)
            t["banda_baja"], t["banda_alta"] = ep.low[:-1][paso, i], ep.high[:-1][paso, i]
            t["confort"] = ep.now[paso].astype(int)
        t[p] = ep.temp[:-1][paso, i]
    t.to_csv(METRICS / "ejemplo_oscilacion.csv", index=False, lineterminator="\n",
             float_format="%.3f")


def confort_por_hora() -> None:
    """v2 en los 66 escenarios, hora a hora: zonas a más de 0,5 °C de la banda, cuánto se abre la
    calefacción en las frías y pérdida de confort media con gente dentro."""
    filas = []
    for b, w in (*SCENARIOS, *NEW_SCENARIOS):
        ep = Episode(DATA_RAW_V2 / b / w / "v2")
        d = ep.dist[:-1]
        perdida = -ep.tracker["normalized_productivity_regret"].where(
            ep.tracker["total_occupancy"] > 0).to_numpy()
        for h in range(6, 19):
            m = (ep.now == 1) & (ep.hour == h)
            fria = d[m] < -0.5
            filas.append({"edificio": b, "clima": w, "hora": h,
                          "fria_pct": 100 * fria.mean(), "caliente_pct": 100 * (d[m] > 0.5).mean(),
                          "recalentamiento_medio": ep.reheat_cmd[m][fria].mean() if fria.any() else np.nan,
                          "perdida_confort": np.nanmean(perdida[ep.hour == h])})
    pd.DataFrame(filas).to_csv(METRICS / "v2_confort_por_hora.csv", index=False,
                               lineterminator="\n", float_format="%.5f")


def main() -> int:
    carpetas = [c for raiz in (DATA_RAW, DATA_RAW_V2) for b, w in SCENARIOS
                for c in sorted((raiz / b / w).glob("*")) if (c / "meta.json").exists()]
    df = pd.DataFrame([medir(Episode(c)) for c in carpetas]).sort_values(
        ["building", "weather", "policy"])
    df.to_csv(METRICS / "oscilacion.csv", index=False, lineterminator="\n", float_format="%.4f")
    ejemplo()
    confort_por_hora()
    print(df.groupby("policy").mean(numeric_only=True).round(2).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
