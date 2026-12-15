#!/usr/bin/env python3
"""Evaluación completa (8640 pasos) de un escenario con evaluate.py del kit."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sbue.jobs import FULL_STEPS
from sbue.kitenv import parse_scenario
from sbue.paths import METRICS
from sbue.registry import append_row, contexto, ejecutar, iniciar_log


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scenario", required=True, help="edificio/clima")
    ap.add_argument("--policy", default="transfer")
    ap.add_argument("--results-dir", default="smart_buildings/results/full_v1")
    ap.add_argument("--log-dir")
    args = ap.parse_args()
    b, w = parse_scenario(args.scenario)
    iniciar_log(f"full_{b}_{w}_{args.policy}", args.log_dir)

    ejecutar([sys.executable, "-m", "smart_buildings.evaluate", "--policies", args.policy,
              "--buildings", b, "--weathers", w, "--steps", str(FULL_STEPS),
              "--results-dir", args.results_dir])
    ruta = ROOT / args.results_dir / b / w / args.policy / "summary.json"
    s = json.loads(ruta.read_text(encoding="utf-8"))
    ok = s["total_steps"] == FULL_STEPS
    append_row(METRICS / "full_eval.csv", {
        **contexto(), "escenario": args.scenario, "politica": args.policy,
        "pasos": s["total_steps"], "total_reward": s["total_reward"],
        "puntuacion_escenario": abs(s["total_reward"]) / s["total_steps"],
        "s_paso": s["seconds_per_step"], "resultado": "OK" if ok else "FALLO"})
    print(f"{args.scenario}: total {s['total_reward']:.4f} en {s['total_steps']} pasos")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
