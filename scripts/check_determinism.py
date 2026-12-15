#!/usr/bin/env python3
"""Ejecuta dos veces el mismo episodio y exige recompensas idénticas bit a bit.

Con 8640 pasos compara además el total con baseline_returns.json (en relativo).
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np

from sbue.jobs import FULL_STEPS
from sbue.kitenv import parse_scenario, simulate
from sbue.paths import METRICS
from sbue.registry import append_row, contexto, evaluar, iniciar_log


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--building", required=True)
    ap.add_argument("--weather", required=True)
    ap.add_argument("--policy", default="pid_water")
    ap.add_argument("--steps", type=int, default=576)
    ap.add_argument("--log-dir")
    args = ap.parse_args()
    escenario = f"{args.building}/{args.weather}"
    parse_scenario(escenario)
    iniciar_log(f"determinismo_{args.building}_{args.weather}_{args.policy}_{args.steps}",
                args.log_dir)

    recompensas = []
    for i in (1, 2):
        tracker, s_paso = simulate(args.building, args.weather, args.policy, args.steps)
        recompensas.append(np.asarray(tracker.rewards))
        print(f"Ejecución {i}: total = {recompensas[-1].sum()!r} ({s_paso:.4f} s/paso)")
        del tracker

    a, b = recompensas
    igual = bool(np.array_equal(a, b))
    total = float(a.sum())
    fila = {**contexto(), "escenario": escenario, "politica": args.policy, "pasos": args.steps,
            "determinista": igual, "max_diferencia": float(np.abs(a - b).max()),
            "total_reward": total, "esperado": "", "diferencia_relativa": "",
            "evaluacion": "sin valor esperado", "resultado": "OK" if igual else "FALLO",
            "s_paso": s_paso}
    ref = json.loads((ROOT / "baseline_returns.json").read_text(encoding="utf-8"))
    esperado = ref.get(escenario, {}).get(args.policy)
    if args.steps == FULL_STEPS and esperado is not None:
        dif, veredicto = evaluar(total, esperado, relativo=True)
        fila |= {"esperado": esperado, "diferencia_relativa": dif, "evaluacion": veredicto}
        if veredicto == "FALLO":
            fila["resultado"] = "FALLO"
    append_row(METRICS / "determinismo.csv", fila)
    print(f"Determinista: {igual} · {fila['evaluacion']} → {fila['resultado']}")
    return 0 if fila["resultado"] == "OK" else 1


if __name__ == "__main__":
    raise SystemExit(main())
