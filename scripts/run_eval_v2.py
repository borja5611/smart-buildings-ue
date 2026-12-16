#!/usr/bin/env python3
"""Evalúa v2 con el programa oficial del kit, sin modificarlo.

`evaluate.py` solo conoce las políticas de su tabla `POLICY_MAP`. Aquí se añade v2 a esa
tabla en memoria y se llama a su `main` con los argumentos de siempre.

Uso: python scripts/run_eval_v2.py --scenario edificio/clima [--steps 8640]
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from smart_buildings import evaluate as kit

from sbue.kitenv import parse_scenario
from sbue.policy_v2 import PoliticaV2


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--steps", type=int, default=8640)
    ap.add_argument("--results-dir", default="smart_buildings/results/full_v2")
    a = ap.parse_args()
    b, w = parse_scenario(a.scenario)
    kit.POLICY_MAP["v2"] = PoliticaV2
    kit.main(["--policies", "v2", "--buildings", b, "--weathers", w, "--steps", str(a.steps),
              "--results-dir", a.results_dir])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
