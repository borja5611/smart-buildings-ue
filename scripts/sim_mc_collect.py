#!/usr/bin/env python3
"""Bloque S1: valor real de cada hora de arranque, medido en el simulador (Montecarlo).

Avanza con v2 hasta las mañanas muestreadas. En cada una, 48 pasos antes de abrir, guarda una
instantánea y ejecuta desde ese mismo estado cada desplazamiento k, con los mismos números
aleatorios, hasta `--horizon` pasos después de abrir. Después sigue con v2 desde el original.

Cada fila del resultado es (mañana, k) con el estado, el retorno G (suma de recompensas, <= 0)
y sus componentes. Con `--twin` hace lo mismo en el gemelo, para la auditoría (no simula).

Uso: python scripts/sim_mc_collect.py --scenario edificio/clima --ks 3 6 9 12
"""

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT), str(ROOT / "scripts")]

import numpy as np
import pandas as pd

from sbue.policy_v3 import T0_STEPS, ConfigV3, PolicyV3
from sbue.registry import ram_pico_mb

MORNINGS = (1, 3, 5, 7, 9, 11)
STEPS = 8640
PARTS = ("malestar", "energia", "emisiones")


def config(k: int, day: int, floor: float) -> ConfigV3:
    return ConfigV3(night_floor_K=floor, schedule_override={day: k} if k else {})


class SimWorld:
    """El simulador real, con instantáneas."""

    def __init__(self, b: str, w: str):
        from sbue.kitenv import load_scenario

        self.env, self.tracker, meta = load_scenario(b, w)
        self.spec = self.env.action_spec()
        self.pol = PolicyV3(meta, self.spec)
        self.tracker.reset()
        self.obs = self.tracker.last_obs

    @property
    def hour_dow(self):
        om = self.pol.om
        return int(om.hour(self.obs)), int(om.dow(self.obs))

    def step(self):
        from smart_buildings.evaluate import validate_action

        self.action = validate_action(self.pol.get_action(self.obs), self.spec)
        self.obs, *_ = self.tracker.step(self.action)
        f = self.tracker.reward_components[-1]
        return np.array([0.6 * abs(f["normalized_productivity_regret"]),
                         0.2 * abs(f["normalized_energy_cost"]),
                         0.2 * abs(f["normalized_carbon_emission"])]), self.tracker.rewards[-1]

    def take(self):
        from sbue import sim_snapshot as snap

        return snap.take(self.tracker, self.pol, self.obs)

    def branch(self, blob, seed: int) -> "SimWorld":
        from sbue import sim_snapshot as snap

        c = object.__new__(SimWorld)
        c.tracker, c.pol, c.obs = snap.restore(blob, seed)
        c.env, c.spec = c.tracker.env, self.spec
        return c

    def resume(self, seed: int) -> None:
        """El original sigue con una semilla propia: las ramas han gastado la suya."""
        from sbue import sim_snapshot as snap

        snap.seed_all(seed)


class TwinWorld:
    """El gemelo con la misma interfaz. Reparte electricidad y gas como energía."""

    def __init__(self, b: str, w: str):
        from oracle_twin import TwinRun
        from sbue.gemelo import Gemelo

        twin = Gemelo(b, w)
        self.run = TwinRun(twin, PolicyV3(twin.meta, None))

    @property
    def pol(self):
        return self.run.pol

    @property
    def hour_dow(self):
        om, o = self.run.g.om, self.run.g.obs[self.run.i]
        return int(om.hour(o)), int(om.dow(o))

    def step(self):
        x = self.run.step()
        self.action = self.run.action
        return np.array([x[0], x[1] + x[2], 0.0]), -x.sum()

    def take(self):
        return self.run.fork()

    def branch(self, blob, seed: int) -> "TwinWorld":
        c = object.__new__(TwinWorld)
        c.run = blob.fork()
        return c

    def resume(self, seed: int) -> None:
        pass


def rollout(world, horizon: int) -> dict:
    """Ejecuta hasta `horizon` pasos después de abrir y resume lo que ha pasado."""
    total, parts, lead = 0.0, np.zeros(3), 0
    n = T0_STEPS + horizon
    for i in range(n):
        p, r = world.step()
        total, parts = total + r, parts + p
        if not lead and i < T0_STEPS and np.any(world.action["discrete_action"][:world.pol.om.K]):
            lead = T0_STEPS - i
    return {"G": total, **dict(zip(PARTS, parts)), "antelacion_real": lead}


def collect(world, mornings, ks, horizon: int) -> list[dict]:
    """Recorre el episodio y prueba todas las k en cada mañana de `mornings`."""
    rows, working, prev = [], -1, None
    for _ in range(STEPS):
        hour, dow = world.hour_dow
        if hour == 2 and prev == 1 and dow < 5:  # 48 pasos antes de abrir a las 6:00
            working += 1
            if working in mornings:
                t0 = time.perf_counter()
                blob, day = world.take(), world.pol.day
                seed = 1000 * working + 7
                for k in ks:
                    t1 = time.perf_counter()
                    c = world.branch(blob, seed)
                    c.pol.cfg = config(k, day, world.pol.cfg.night_floor_K)
                    out = rollout(c, horizon)
                    rows.append({"manana": working, "dia": day, "k": k, **c.pol.morning, **out,
                                 "segundos": time.perf_counter() - t1})
                    del c
                world.resume(seed + 1)
                print(f"mañana {working} (día {day}): "
                      + ", ".join(f"k={r['k']} G={r['G']:.4f}" for r in rows[-len(ks):])
                      + f" · {time.perf_counter() - t0:.0f} s", flush=True)
                if working == max(mornings):
                    break
        prev = hour
        world.step()
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--ks", type=int, nargs="+", required=True, help="además de k = 0")
    ap.add_argument("--mornings", type=int, nargs="+", default=list(MORNINGS))
    ap.add_argument("--horizon", type=int, default=144)
    ap.add_argument("--twin", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    b, w = a.scenario.split("/")
    t0 = time.perf_counter()
    world = (TwinWorld if a.twin else SimWorld)(b, w)
    ks = [0, *[k for k in a.ks if k]]
    df = pd.DataFrame(collect(world, set(a.mornings), ks, a.horizon))
    if len(df) != len(a.mornings) * len(ks):
        raise RuntimeError(f"Se esperaban {len(a.mornings) * len(ks)} filas y hay {len(df)}")
    df.insert(0, "escenario", a.scenario)
    df.insert(1, "edificio", b)
    df.insert(2, "ciudad", w.split("_")[0])
    df["horizonte"], df["origen"] = a.horizon, "gemelo" if a.twin else "simulador"
    out = ROOT / (a.out or ("results/v3/s1_gemelo" if a.twin else "results/v3/s1"))
    out.mkdir(parents=True, exist_ok=True)
    tmp = out / f"{b}__{w}.tmp"
    df.to_parquet(tmp, index=False)
    tmp.replace(out / f"{b}__{w}.parquet")
    print(f"{a.scenario}: {len(df)} filas en {time.perf_counter() - t0:.0f} s, "
          f"RAM {ram_pico_mb():.0f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
