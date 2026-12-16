#!/usr/bin/env python3
"""Bloque S0: comprueba en el simulador que las instantáneas son exactas.

En dos escenarios (el edificio más pequeño y el más grande) avanza 300 pasos con v2,
guarda una instantánea y ejecuta 144 pasos tres veces: con el original y con dos
restauraciones de la misma semilla. Escribe results/v3/s0.json.
"""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np

from sbue.kitenv import load_scenario, parse_scenario
from sbue.registry import ahora, kit_commit, ram_pico_mb, repo_commit

ESCENARIOS = ("building_train_8/atlanta_1", "building_train_2/fairbanks_2")
ANTES, DESPUES, SEMILLA = 300, 144, 42
TOLERANCIA = 1e-4


def avanzar(tracker, pol, obs, spec, pasos: int):
    """Ejecuta `pasos` y devuelve (obs, recompensas de esos pasos)."""
    from smart_buildings.evaluate import validate_action

    n = len(tracker.rewards)
    for _ in range(pasos):
        obs, *_ = tracker.step(validate_action(pol.get_action(obs), spec))
    return obs, np.array(tracker.rewards[n:])


def probar(escenario: str) -> dict:
    from sbue import sim_snapshot as snap
    from sbue.policy_v2 import PoliticaV2

    env, tracker, meta = load_scenario(*parse_scenario(escenario))
    spec = env.action_spec()
    pol = PoliticaV2(meta, spec)
    tracker.reset()
    t0 = time.perf_counter()
    obs, _ = avanzar(tracker, pol, tracker.last_obs, spec, ANTES)
    s_paso = (time.perf_counter() - t0) / ANTES

    t0 = time.perf_counter()
    blob = snap.take(tracker, pol, obs)
    s_take = time.perf_counter() - t0
    obs_o, r_o = avanzar(tracker, pol, obs, spec, DESPUES)
    copias, s_restore = [], []
    for _ in range(2):
        t0 = time.perf_counter()
        copia = snap.restore(blob, SEMILLA)
        s_restore.append(time.perf_counter() - t0)
        obs_c, r_c = avanzar(*copia, spec, DESPUES)
        copias.append((r_c, obs_c))
        del copia
    (r_a, o_a), (r_b, o_b) = copias
    escala = max(abs(r_o.sum()), 1e-12)
    res = {
        "escenario": escenario,
        "restauraciones_identicas": bool(np.array_equal(r_a, r_b) and np.array_equal(o_a, o_b)),
        "dif_relativa_original": float(abs(r_a.sum() - r_o.sum()) / escala),
        "dif_max_temperatura_obs": float(np.abs(o_a - obs_o).max()),
        "recompensa_original": float(r_o.sum()), "recompensa_restaurada": float(r_a.sum()),
        "mb": len(blob) / 1e6, "s_take": s_take, "s_restore": float(np.mean(s_restore)),
        "s_paso": s_paso, "ram_pico_mb": ram_pico_mb(),
    }
    res["cumple"] = res["restauraciones_identicas"] and res["dif_relativa_original"] < TOLERANCIA
    print(json.dumps(res, indent=1), flush=True)
    return res


def main() -> int:
    filas = [probar(e) for e in ESCENARIOS]
    destino = ROOT / "results" / "v3" / "s0.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps({
        "fecha": ahora(), "repo_commit": repo_commit(), "kit_commit": kit_commit(),
        "pasos_previos": ANTES, "pasos_medidos": DESPUES, "semilla": SEMILLA,
        "cumple": all(f["cumple"] for f in filas), "escenarios": filas}, indent=1) + "\n",
        encoding="utf-8", newline="\n")
    print(f"\nCriterio de S0: {'SE CUMPLE' if all(f['cumple'] for f in filas) else 'NO SE CUMPLE'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
