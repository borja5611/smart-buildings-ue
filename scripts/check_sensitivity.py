#!/usr/bin/env python3
"""¿Cuánto cambia el resultado si la política ve temperaturas con un error ínfimo?

Suma a la temperatura de cada zona un ruido de millonésimas de grado, del orden
del redondeo de float32, solo en lo que ve la política. Si la media se mueve tanto
como entre dos máquinas, esa diferencia la explica el redondeo y no un fallo del
código. El resultado sin ruido sale de short_compare.csv.
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np

from sbue.kitenv import parse_scenario, simulate
from sbue.paths import METRICS
from sbue.registry import append_row, contexto, iniciar_log, read_csv

RUIDO = 1e-6  # en unidades normalizadas: 5 millonésimas de kelvin


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scenario", required=True, help="edificio/clima")
    ap.add_argument("--policy", default="transfer", help="clave de POLICY_MAP")
    ap.add_argument("--steps", type=int, default=2016)
    ap.add_argument("--log-dir")
    args = ap.parse_args()
    b, w = parse_scenario(args.scenario)
    iniciar_log(f"sensibilidad_{b}_{w}_{args.policy}", args.log_dir)

    base = [f for f in read_csv(METRICS / "short_compare.csv")
            if (f["escenario"], f["politica"], f["pasos"])
            == (args.scenario, args.policy, str(args.steps))]
    if not base:
        raise SystemExit("Falta el resultado sin ruido en short_compare.csv (bloque M1)")
    rng = np.random.default_rng(42)

    def ver(obs):
        # Las temperaturas de zona son los valores normalizados; el resto no se toca.
        obs = np.array(obs, dtype=np.float32)
        obs[idx] += rng.normal(0.0, RUIDO, len(idx)).astype(np.float32)
        return obs

    idx = np.array(indices_temperatura(b))
    tracker, s_paso = simulate(b, w, args.policy, args.steps, ver)
    media, sin_ruido = float(sum(tracker.rewards)) / args.steps, float(base[-1]["mean_reward"])
    append_row(METRICS / "sensibilidad.csv", {
        **contexto(), "escenario": args.scenario, "politica": args.policy, "pasos": args.steps,
        "ruido_K": RUIDO * 5, "media_sin_ruido": sin_ruido, "media_con_ruido": media,
        "cambio": abs(media - sin_ruido), "s_paso": s_paso})
    print(f"{args.scenario} {args.policy}: {sin_ruido:.6f} → {media:.6f}")
    return 0


def indices_temperatura(building: str) -> list[int]:
    """Posiciones de la temperatura de zona, de la tabla que exporta M1-03."""
    filas = read_csv(METRICS / f"zona_equipo_{building}.csv")
    return [int(f["obs_idx_temp"]) for f in filas]


if __name__ == "__main__":
    raise SystemExit(main())
