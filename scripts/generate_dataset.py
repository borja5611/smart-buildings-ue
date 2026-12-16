#!/usr/bin/env python3
"""Genera episodios del dataset (obs, acción y tracker de cada paso).

Con --scenario y --policy ejecuta un solo episodio, que es como lo usan los
bloques M1 y M2. Sin ellos recorre todos los pedidos, en secuencia.
"""

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sbue.jobs import (CORE_POLICIES, DATASET_POLICIES, DATASET_STEPS, EXPERIMENTOS,
                       MINI_SCENARIOS, MINI_STEPS, V2_VARIANTS, V3_VARIANTS, ZONES)
from sbue.kitenv import list_scenarios, parse_scenario
from sbue.paths import METRICS
from sbue.recorder import record_episode
from sbue.registry import append_row, contexto, iniciar_log


def hecho(destino: Path, steps: int) -> bool:
    try:
        return json.loads((destino / "meta.json").read_text(encoding="utf-8"))["steps"] == steps
    except (OSError, ValueError, KeyError):
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scenario", help="edificio/clima (un solo episodio, junto con --policy)")
    ap.add_argument("--policy", choices=(*DATASET_POLICIES, "v2", *V2_VARIANTS, *EXPERIMENTOS,
                                          *V3_VARIANTS))
    ap.add_argument("--buildings", nargs="*", default=list(ZONES))
    ap.add_argument("--policies", nargs="*", choices=DATASET_POLICIES)
    ap.add_argument("--steps", type=int)
    ap.add_argument("--out")
    ap.add_argument("--mini", action="store_true", help="los 15 episodios de M1-05…19")
    ap.add_argument("--skip-existing", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument("--log-dir")
    args = ap.parse_args()
    if bool(args.scenario) != bool(args.policy):
        ap.error("--scenario y --policy van juntos")

    steps = args.steps or (MINI_STEPS if args.mini else DATASET_STEPS)
    politicas = args.policies or (CORE_POLICIES if args.mini else DATASET_POLICIES)
    out = ROOT / (args.out or ("data/raw_mini" if args.mini else "data/raw"))
    if args.scenario:
        pares = [(*parse_scenario(args.scenario), args.policy)]
        nombre = f"dataset_{args.scenario.replace('/', '_')}_{args.policy}_{steps}"
    else:
        esc = MINI_SCENARIOS if args.mini else [
            (b, w) for b, w in list_scenarios() if b in args.buildings]
        pares = [(b, w, p) for b, w in esc for p in politicas]
        nombre = f"dataset_{out.name}_{steps}"
    iniciar_log(nombre, args.log_dir)

    pendientes = [x for x in pares
                  if not (args.skip_existing and hecho(out.joinpath(*x), steps))]
    print(f"{len(pares)} episodios, {len(pares) - len(pendientes)} ya hechos")
    segundos = zonas = 0.0
    for i, (b, w, p) in enumerate(pendientes, 1):
        info = record_episode(b, w, p, steps, out)
        append_row(METRICS / "episodios.csv", {
            **contexto(), "destino": out.relative_to(ROOT).as_posix(), "escenario": f"{b}/{w}",
            "politica": p, "pasos": steps, "total_reward": info["total_reward"],
            "max_desalineacion_K": info["max_misalignment_K"],
            "s_paso": info["seconds_per_step"], "ram_pico_mb": info["ram_pico_mb"]})
        segundos += info["seconds_per_step"] * steps
        zonas += ZONES.get(b, 50)
        resto = sum(ZONES.get(x[0], 50) for x in pendientes[i:]) * segundos / zonas
        fin = dt.datetime.now() + dt.timedelta(seconds=resto)
        print(f"[{i}/{len(pendientes)}] {b}/{w}/{p}: {info['seconds_per_step']:.4f} s/paso, "
              f"desalineación {info['max_misalignment_K']:.1e} K · fin estimado {fin:%H:%M}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
