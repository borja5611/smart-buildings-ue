#!/usr/bin/env python3
"""Un episodio corto de una política; añade una fila a short_compare.csv."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sbue.kitenv import parse_scenario, simulate
from sbue.paths import METRICS
from sbue.registry import append_row, contexto, iniciar_log, ram_pico_mb


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scenario", required=True, help="edificio/clima")
    ap.add_argument("--policy", required=True, help="clave de POLICY_MAP")
    ap.add_argument("--steps", type=int, default=2016)
    ap.add_argument("--log-dir")
    args = ap.parse_args()
    b, w = parse_scenario(args.scenario)
    iniciar_log(f"short_{b}_{w}_{args.policy}_{args.steps}", args.log_dir)

    tracker, s_paso = simulate(b, w, args.policy, args.steps)
    comp = tracker.reward_components
    total = float(sum(tracker.rewards))
    fila = {
        **contexto(), "escenario": args.scenario, "politica": args.policy, "pasos": args.steps,
        "mean_reward": total / args.steps, "total_reward": total,
        "suma_regret": float(sum(c["normalized_productivity_regret"] for c in comp)),
        "suma_energia": float(sum(c["normalized_energy_cost"] for c in comp)),
        "suma_carbono": float(sum(c["normalized_carbon_emission"] for c in comp)),
        "n_zonas": len(tracker.zone_ids), "s_paso": s_paso, "ram_pico_mb": ram_pico_mb(),
    }
    append_row(METRICS / "short_compare.csv", fila)
    print("\n".join(f"{k}: {v}" for k, v in fila.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
