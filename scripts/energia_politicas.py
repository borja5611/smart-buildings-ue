"""Energía física, coste en dólares y carbono de v2 y de la mejor referencia en los 30 escenarios del kit.

La puntuación del kit solo da la parte normalizada y ponderada del coste. Los episodios grabados guardan,
paso a paso, el coste de la electricidad y del gas en dólares y el carbono emitido en kg. Con las mismas
tarifas que usa el kit (céntimos/kWh según la hora y el día; $/1000 pies³ de gas según el mes), el coste
de cada paso se convierte en energía: kWh = coste / precio.

También mide qué parte del coste se gasta en horario de confort sin nadie en el edificio (festivos). v2 y v3
leen el número de ocupantes como si estuviera normalizado y lo creen siempre positivo (decisión D69): en
horario de confort climatizan aunque no haya nadie. Este coste es el máximo que se podría ahorrar con la
regla corregida.

No simula: lee data/raw (referencias) y data/raw_v2 (v2). Escribe results/metrics/energia_politicas.csv.
Uso: python scripts/energia_politicas.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
import pandas as pd
from smart_buildings.smart_control.reward import electricity_energy_cost as ele
from smart_buildings.smart_control.reward.natural_gas_energy_cost import GAS_PRICE_BY_MONTH_SOURCE
from smart_buildings.smart_control.utils import constants, conversion_utils

from sbue.gemelo import cargar
from sbue.jobs import SCENARIOS
from sbue.paths import DATA_RAW, METRICS

DATA_RAW_V2 = ROOT / "data" / "raw_v2"
ORIGEN = {"v2": DATA_RAW_V2, "pid_water": DATA_RAW}


def energia(tracker: pd.DataFrame, confort: np.ndarray) -> dict:
    ts = pd.to_datetime(tracker["timestamp"])
    laborable = np.array([conversion_utils.is_work_day(t) for t in ts])
    hora = ts.dt.hour.to_numpy()
    centimos = np.where(laborable, np.array(ele.WEEKDAY_PRICE_BY_HOUR)[hora], np.array(ele.WEEKEND_PRICE_BY_HOUR)[hora])
    usd_kwh_gas = np.array(GAS_PRICE_BY_MONTH_SOURCE)[ts.dt.month.to_numpy() - 1] / constants.KWH_PER_KFT3_GAS
    e, g = tracker["electricity_energy_cost"].to_numpy(), tracker["natural_gas_energy_cost"].to_numpy()
    vacio = confort & (tracker["total_occupancy"].to_numpy() == 0)
    return {"pasos": len(tracker), "usd_electricidad": e.sum(), "usd_gas": g.sum(), "usd_total": e.sum() + g.sum(),
            "kwh_electricidad": (e / (centimos / 100)).sum(), "kwh_gas": (g / usd_kwh_gas).sum(),
            "kg_carbono": tracker["carbon_emitted"].sum(),
            "coste_normalizado": tracker["normalized_energy_cost"].mean(),
            "pasos_confort": int(confort.sum()), "pasos_confort_vacios": int(vacio.sum()),
            "usd_confort_vacio": (e + g)[vacio].sum()}


def main() -> int:
    filas = []
    for b, w in SCENARIOS:
        for pol, raiz in ORIGEN.items():
            _, om, obs, _, _, tracker = cargar(b, w, pol, raiz)
            confort = obs[:len(tracker), om.building["comfort_mode_now"]] > 0.5
            filas.append({"edificio": b, "clima": w, "politica": pol} | energia(tracker, confort))
    d = pd.DataFrame(filas)
    d["kwh_total"] = d.kwh_electricidad + d.kwh_gas
    assert d.pasos.eq(8640).all(), "hay episodios incompletos"
    d.to_csv(METRICS / "energia_politicas.csv", index=False, float_format="%.6f", lineterminator="\n")
    tot = d.groupby("politica")[["usd_total", "kwh_electricidad", "kwh_gas", "kwh_total", "kg_carbono",
                                  "coste_normalizado", "pasos_confort", "pasos_confort_vacios",
                                  "usd_confort_vacio"]].sum()
    print(tot.round(1).to_string())
    print((tot.loc["v2"] / tot.loc["pid_water"]).round(3).to_string())
    print("coste de v2 en horario de confort sin nadie:", f'{100 * tot.loc["v2", "usd_confort_vacio"] / tot.loc["v2", "usd_total"]:.1f} %')
    return 0


if __name__ == "__main__":
    sys.exit(main())
