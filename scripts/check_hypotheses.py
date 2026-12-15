"""Repite H1, H2 y H4 teniendo en cuenta el retardo del sensor de zona.

El sensor devuelve la temperatura del principio del paso: la orden de la fila t se nota en
dT_next de la fila t+1. Las pruebas originales del notebook 04 emparejaban la orden con
su propia fila, es decir, con un cambio que aún no había ocurrido.

Como esta revisión se plantea después de ver los datos, cada resultado se calcula por
separado en los edificios de entrenamiento y en building_train_7, que no se usó para
plantearla: solo se da por bueno si sale en los dos.

Uso: python scripts/check_hypotheses.py   (unos 4 minutos, no simula)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from sbue.gemelo import X_W, ajustar, cargar, planta
from sbue.jobs import SCENARIOS, TEST_BUILDING
from sbue.obsmap import OUTSIDE_FIELD
from sbue.paths import METRICS

POLITICAS = ("v1", "pid_water", "explorer", "explorer_v1", "fixed_setpoint", "pid", "bang_bang")


def escenario(b: str, w: str) -> list[dict]:
    coef = ajustar(b, w)
    filas = []
    for pol in POLITICAS:
        _, om, obs, cont, disc, tr = cargar(b, w, pol)
        s = om.zone_temps_K(obs)
        ext, tw = obs[:-2, om.building[OUTSIDE_FIELD]], obs[:-2, om.idx(
            "hws_supply_water_temperature_sensor")]
        y = s[2:] - s[1:-1]
        g, ts, p = planta(om, s[1:-1], ext, tw, cont[:-1], disc[:-1])
        pos = om.zone_array("ahu_pos")
        on = disc[:, pos] > 0
        rec = np.clip((cont[:, om.zone_array("act_reheat")] + 1) / 2, 0, 1)
        # Calor que pone la batería y calor que ponen el aire y el entorno, en K por paso.
        sal = np.zeros_like(ts)
        for a in om.ahus:
            z = pos == a.pos
            ret = (p["pesos"][:, z] * s[1:-1][:, z]).sum(1)
            mz = p["rec"][:, a.pos] * ret + (1 - p["rec"][:, a.pos]) * ext
            sal[:, z] = np.where(p["caudal"][:, a.pos] > 0, np.minimum(mz, p["cons"][:, a.pos]),
                                 0)[:, None]
        k = coef[:, 0] * X_W
        bateria = np.where(g > 0, k * g * (ts - sal), 0.0)
        aire = np.where(g > 0, k * g * (sal - s[2:]), 0.0)
        sub = slice(0, None, 7)
        mismo = spearmanr(rec[1:-1][sub].ravel(), (s[2:-1] - s[1:-2])[sub].ravel()).statistic \
            if rec.std() > 0 else np.nan
        real = spearmanr(rec[:-1][sub].ravel(), y[sub].ravel()).statistic if rec.std() > 0 else np.nan
        # H1: pendiente frente al exterior, descontado el calor que pone el aire.
        d = ext[:, None] - s[1:-1]
        fila = {"edificio": b, "estacion": w.rsplit("_", 1)[0], "politica": pol,
                "h2_misma_fila": mismo, "h2_con_retardo": real,
                "bateria_K": np.abs(bateria).mean(), "aire_K": np.abs(aire).mean()}
        limpio = y - k * g * (ts - s[2:])
        for nombre, m, v in (("h1_off", ~on[:-1], y), ("h1_on", on[:-1], y),
                             ("h1_on_sin_hvac", on[:-1], limpio)):
            if m.sum() > 500:
                dd, yy = d[m], v[m]
                fila[nombre] = np.cov(dd, yy)[0, 1] / dd.var()
        t = tr.assign(h=pd.to_datetime(tr.timestamp).dt.hour)
        perd = -t.normalized_productivity_regret.where(t.total_occupancy > 0)
        por = perd.groupby(t.h).mean()
        fila["h4_primeras"], fila["h4_resto"] = por.loc[6:8].mean(), por.loc[9:18].mean()
        filas.append(fila)
    return filas


def main() -> int:
    d = pd.DataFrame([f for e in SCENARIOS for f in escenario(*e)])
    d["grupo"] = np.where(d.edificio == TEST_BUILDING, "test", "entrenamiento")
    d.to_csv(METRICS / "hipotesis_retardo.csv", index=False, float_format="%.6f",
             lineterminator="\n")
    num = d.select_dtypes("number").columns
    print(d.groupby("grupo")[num].mean().round(4).T.to_string())
    print(d.groupby(["grupo", "estacion"])[num].mean().round(4).T.to_string())
    frio = d[d.estacion.isin(["fairbanks", "denver"])]
    print(frio.groupby(["politica"])[["h4_primeras", "h4_resto"]].mean().round(4).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
