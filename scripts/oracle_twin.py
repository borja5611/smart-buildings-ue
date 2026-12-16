#!/usr/bin/env python3
"""Techo del arranque y efecto del mínimo nocturno, en el gemelo (no simula con el kit).

`--levers start`: programación dinámica con modelo conocido, con avance voraz por días. En
cada laborable se prueban varios desplazamientos k del arranque desde las 0:00 hasta las
12:00 en copias del gemelo, se elige el de menor coste y se sigue con él. Conoce el futuro:
es un techo, no una política.
`--levers none`: un episodio normal, para medir otro mínimo nocturno con `--floor`.

Uso: python scripts/oracle_twin.py --scenario building_train_8/atlanta_1 --levers start
"""

import argparse
import copy
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

import numpy as np

from sbue.gemelo import TANQUE_J_K, TANQUE_R, X_W, Gemelo, planta, potencia
from sbue.obsmap import OUTSIDE_FIELD
from sbue.policy_v3 import ConfigV3, PolicyV3
from sbue.registry import ram_pico_mb

SHIFTS = (-6, 0, 3, 6, 9, 12, 18)
STEPS = 8640
NOON = 144


class TwinRun:
    """El gemelo de `Gemelo.correr`, paso a paso y con un estado que se puede copiar."""

    def __init__(self, twin: Gemelo, policy):
        self.g, self.pol, self.i = twin, policy, 0
        om = twin.om
        self.s = om.zone_temps_K(twin.obs[0])
        self.t = self.s.copy()
        self.yp, self.xp = np.zeros(om.V), np.zeros(om.V)
        self.i_tw = om.idx("hws_supply_water_temperature_sensor")
        self.tw = float(twin.obs[0, self.i_tw])

    def fork(self) -> "TwinRun":
        """Copia independiente. Los vectores se sustituyen en cada paso, nunca se editan."""
        c = copy.copy(self)
        c.pol = copy.copy(self.pol)
        return c

    def step(self) -> np.ndarray:
        """Avanza 5 minutos. Devuelve (malestar, electricidad, gas) en puntos."""
        g, om, c, i = self.g, self.g.om, self.g.coef, self.i
        i_ext, i_c = om.building[OUTSIDE_FIELD], om.building["comfort_mode_now"]
        t, tw = self.t, self.tw
        o = g.obs[i].astype(np.float32)
        o[om.i_temp] = (self.s - om.temp_mean) / om.temp_std
        o[self.i_tw] = tw
        a = self.pol.get_action(o)
        self.action = a
        ext = g.obs[i, i_ext]
        cap, ts, p = planta(om, t, ext, tw, a["continuous_action"].astype(float),
                            a["discrete_action"])
        cap, ts = cap[0], ts[0]
        rest = (t + c[:, 1] * self.yp + c[:, 2] * self.xp + c[:, 3] * (t - 295)
                + c[:, 4] * (ext - 295) + c[:, 5] + c[:, 6] * g.obs[i, i_c])
        kg = c[:, 0] * cap * X_W
        tn = (rest + kg * ts) / (1 + kg)
        self.yp, self.xp = tn - t, cap * (ts - tn) * X_W
        self.s, self.t = t, tn
        cons = 310.0 + (float(a["continuous_action"][om.water_temp]) + 1) * 20.0
        q, perd = float(p["bateria"][0]), (tw - ext) / TANQUE_R
        burn = min(max(TANQUE_J_K * (cons - tw) / 300 + q + perd, 0.0),
                   max(q, 0.0) + perd + TANQUE_J_K * 0.5 / 60)
        self.tw = tw + (burn - q - perd) * 300 / TANQUE_J_K
        el, _, _ = potencia(om, p, tn, g.obs[i + 1, i_ext])
        pr, h, lab = g.precios[g.mes[i]], g.hora[i], bool(g.lab[i])
        conf = 0.0
        if g.ocup[i]:
            lo, hi = (294.0, 297.0) if g.obs[i + 1, i_c] > 0.5 else (289.0, 298.0)
            dev = np.maximum(np.maximum(lo - tn, tn - hi), 0.0)
            conf = 0.6 * float(np.where(dev <= 5, dev / 5, 1 + ((dev - 5) / 5) ** 2).mean())
        self.i += 1
        return np.array([conf, float(el[0]) * pr.elec[lab][h], burn * pr.gas[lab][h]])

    def run(self, steps: int) -> np.ndarray:
        """Suma de (malestar, electricidad, gas) en los próximos `steps` pasos."""
        out = np.zeros(3)
        for _ in range(min(steps, STEPS - self.i)):
            out += self.step()
        return out


def make_policy(twin: Gemelo, **cfg) -> PolicyV3:
    return PolicyV3(twin.meta, None, ConfigV3(**cfg))


def summary(total: np.ndarray) -> dict:
    m = total / STEPS
    return {"puntuacion": float(m.sum()), "confort": float(m[0]), "electricidad": float(m[1]),
            "gas": float(m[2])}


def oracle(twin: Gemelo, floor: float) -> tuple[dict, list]:
    """Elige k cada laborable mirando el futuro y repite el episodio con esas elecciones."""
    run = TwinRun(twin, make_policy(twin, night_floor_K=floor, schedule_override={}))
    hours, dow = twin.om.hour(twin.obs), twin.om.dow(twin.obs)
    midnights = [i for i in range(1, STEPS) if hours[i] < hours[i - 1]]
    chosen, log = {}, []
    for day, start in enumerate(midnights, 1):
        run.run(start - run.i)
        if dow[start] >= 5 or start + NOON > STEPS:
            continue
        costs, states = {}, {}
        for k in SHIFTS:
            branch = run.fork()
            branch.pol.cfg = ConfigV3(night_floor_K=floor, schedule_override={**chosen, day: k})
            costs[k] = branch.run(NOON)
            states[k] = branch.pol.morning
        best = min(SHIFTS, key=lambda k: (costs[k].sum(), abs(k)))
        chosen[day] = best
        run.pol.cfg = ConfigV3(night_floor_K=floor, schedule_override=dict(chosen))
        log.append({"dia": day, "k": best, "estado": states[0],
                    "costes": {str(k): [float(x) for x in v] for k, v in costs.items()}})
    final = TwinRun(twin, make_policy(twin, night_floor_K=floor, schedule_override=chosen))
    return summary(final.run(STEPS)), log


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--levers", choices=("start", "none"), default="start")
    ap.add_argument("--floor", type=float, default=285.0)
    ap.add_argument("--out", default="results/v3/gemelo")
    a = ap.parse_args()
    t0 = time.perf_counter()
    b, w = a.scenario.split("/")
    twin = Gemelo(b, w)
    res = {"escenario": a.scenario, "palanca": a.levers, "suelo_K": a.floor, "origen": "gemelo"}
    if a.levers == "start":
        res["v2"] = summary(TwinRun(twin, make_policy(twin)).run(STEPS))
        res["resultado"], res["dias"] = oracle(twin, a.floor)
    else:
        res["resultado"] = summary(
            TwinRun(twin, make_policy(twin, night_floor_K=a.floor)).run(STEPS))
    res.update(segundos=time.perf_counter() - t0, ram_pico_mb=ram_pico_mb())
    out = ROOT / a.out / f"{b}__{w}__{a.levers}_{a.floor:g}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{a.scenario} {a.levers} {a.floor:g}: {res['resultado']['puntuacion']:.5f}"
          + (f" (v2 {res['v2']['puntuacion']:.5f})" if "v2" in res else "")
          + f" · {res['segundos']:.0f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
