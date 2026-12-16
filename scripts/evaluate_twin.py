"""Evalúa políticas en el gemelo aprendido (no simula nada con el kit).

Sirve para dos cosas: comprobar que el gemelo reproduce las puntuaciones reales de v1 y
pid_water, y tantear v2 antes de gastar horas de simulación.

Uso: python scripts/evaluate_twin.py --policies v2 v1 --buildings building_train_8
     python scripts/evaluate_twin.py --policies v2 --scenarios building_0522/fairbanks_3
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

import pandas as pd

from sbue.gemelo import Gemelo
from sbue.jobs import SCENARIOS, ZONES
from sbue.paths import METRICS
from sbue.policy_v2 import VARIANTES, PoliticaV2


def crear(nombre: str, meta):
    from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy
    from smart_buildings.baselines.transfer_policy import TransferPolicy

    if nombre in VARIANTES:
        return PoliticaV2(meta, None, VARIANTES[nombre])
    return {"v1": TransferPolicy, "pid_water": PIDWaterResetPolicy}[nombre](meta, None)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--policies", nargs="*", default=["v2"])
    ap.add_argument("--buildings", nargs="*", default=list(ZONES))
    ap.add_argument("--scenarios", nargs="*", help="edificio/clima; admite los nuevos (M4)")
    ap.add_argument("--steps", type=int, default=8640)
    a = ap.parse_args()
    real = pd.read_csv(METRICS / "puntuaciones.csv").query("conjunto != 'octubre'").set_index(
        ["edificio", "clima", "politica"]).puntuacion
    salida = METRICS / "gemelo.csv"
    clave = ["edificio", "clima", "politica", "pasos"]
    filas = []
    escenarios = ([tuple(e.split("/")) for e in a.scenarios] if a.scenarios
                  else [e for e in SCENARIOS if e[0] in a.buildings])
    for b, w in escenarios:
        g = Gemelo(b, w)
        for p in a.policies:
            r = g.correr(crear(p, g.meta), a.steps)
            filas.append({"edificio": b, "clima": w, "politica": p, "pasos": a.steps, **r,
                          "real": real.get((b, w, p), float("nan"))})
            print(f"{b}/{w:12} {p:15} gemelo {r['puntuacion']:.4f}  confort {r['confort']:.4f}  "
                  f"real: v1 {real[b, w, 'v1']:.4f}, pid_water {real[b, w, 'pid_water']:.4f}",
                  flush=True)
        d = pd.DataFrame(filas)
        if salida.exists():
            d = pd.concat([pd.read_csv(salida), d]).drop_duplicates(clave, keep="last")
        d.sort_values(clave).to_csv(salida, index=False, float_format="%.6f", lineterminator="\n")
    print(pd.DataFrame(filas).groupby("politica")[["puntuacion", "confort", "electricidad", "gas",
                                                   "real"]].mean().round(4).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
