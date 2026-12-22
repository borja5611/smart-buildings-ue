"""Evaluación prospectiva del modelo térmico de la política v2.

`train_thermal.py` midió el error de la ecuación de cada zona con el calor del aire calculado con la
temperatura del final del paso, que en el momento de predecir todavía no se conoce. La ecuación es
implícita en esa temperatura:

    T' - T = resto + k·G·(Ts - T')      ->      T' = (T + resto + k·G·Ts) / (1 + k·G)

Aquí se mide el error de verdad: la temperatura dentro de 5 minutos se predice con la ecuación
despejada, que es como la usa la política (`termico.siguiente`, `policy_v2`), y solo con información
anterior. Todo lo demás es igual que en `train_thermal.py`: los mismos cuatro modelos, la misma
validación dejando fuera un edificio y las mismas políticas de evaluación. La escala de los
coeficientes se calcula dentro de cada pliegue, solo con los edificios de entrenamiento.

El edificio de test se mide con el modelo que usa la política (`models/termico_v2.json`), sin
reentrenarlo.

No cambia ningún modelo ni simula nada: lee los episodios grabados en data/raw.
Escribe results/metrics/modelo_termico_prospectivo.csv y modelo_termico_prospectivo.json.

Uso: python scripts/evaluar_termico.py   (unos minutos)
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from sbue.gemelo import X_W, ajustar, cargar, planta
from sbue.jobs import SCENARIOS
from sbue.obsmap import OUTSIDE_FIELD
from sbue.paths import KIT_SCENARIOS, METRICS
from sbue.policy_v2 import MODELO, geometria, variables

TEST = "building_train_7"
POLITICAS = ("v1", "pid_water", "explorer")     # las mismas que train_thermal.py


def modelos():
    return {
        "media": DummyRegressor(),
        "lineal": LinearRegression(fit_intercept=False),
        "ridge": make_pipeline(StandardScaler(), Ridge(alpha=1.0)),
        "bosque": RandomForestRegressor(300, min_samples_leaf=5, random_state=42, n_jobs=1),
    }


def senales(b: str, w: str, pol: str):
    """Lo que se sabe en cada paso y la temperatura que de verdad hubo después, por zona.

    Filas alineadas como en `gemelo.matriz`: la fila i usa el paso anterior (i-1) como inercia.
    """
    _, om, obs, cont, disc, _ = cargar(b, w, pol)
    s = om.zone_temps_K(obs)
    ext = obs[:-2, om.building[OUTSIDE_FIELD]]
    tw = obs[:-2, om.idx("hws_supply_water_temperature_sensor")]
    g, ts, _ = planta(om, s[1:-1], ext, tw, cont[:-1], disc[:-1])
    t, t_sig = s[1:-1], s[2:]
    y = t_sig - t
    x = g * (ts - t_sig) * X_W
    conf = obs[:-2, om.building["comfort_mode_now"]]
    return {"t": t[1:], "t_sig": t_sig[1:], "y_prev": y[:-1], "x_prev": x[:-1], "g": g[1:], "ts": ts[1:],
            "ext": ext[1:, None], "conf": conf[1:, None], "y": y[1:], "x": x[1:]}


def errores(b: str, w: str, coefs: dict) -> dict:
    """Para cada juego de coeficientes, error a 5 minutos de la ecuación despejada (prospectivo) y de la forma
    implícita, en K. Cada episodio se lee una sola vez."""
    acum = {n: {"pro": [], "imp": [], "base": []} for n in coefs}
    for pol in POLITICAS:
        d = senales(b, w, pol)
        for n, coef in coefs.items():
            c = coef.T[:, None, :]          # (7, 1, zonas)
            resto = (c[1] * d["y_prev"] + c[2] * d["x_prev"] + c[3] * (d["t"] - 295.0) + c[4] * (d["ext"] - 295.0)
                     + c[5] + c[6] * d["conf"])
            kg = c[0] * d["g"] * X_W
            pred = (d["t"] + resto + kg * d["ts"]) / (1.0 + kg)
            acum[n]["pro"].append((pred - d["t_sig"]).ravel())
            acum[n]["imp"].append((d["y"] - (c[0] * d["x"] + resto)).ravel())
            acum[n]["base"].append(d["y"].ravel())
        del d
    salida = {}
    for n, a in acum.items():
        pro, imp, base = (np.concatenate(a[k]) for k in ("pro", "imp", "base"))
        salida[n] = {"mae_K": np.abs(pro).mean(), "rmse_K": np.sqrt((pro ** 2).mean()),
                     "mae_implicito_K": np.abs(imp).mean(), "mae_sin_cambio_K": np.abs(base).mean(),
                     "rmse_sin_cambio_K": np.sqrt((base ** 2).mean()), "filas": len(pro)}
    return salida


def main() -> int:
    coef, geo = {}, {}
    for b, w in SCENARIOS:
        coef[b, w] = ajustar(b, w)
        if b not in geo:
            meta, om, *_ = cargar(b, w, "all_off")
            for k in ("floor_plan", "zone_map"):
                meta[k] = np.load(KIT_SCENARIOS / b / w / f"{k}.npy")
            geo[b] = variables(*geometria(meta, om))
    print("ecuaciones de cada zona ajustadas", flush=True)

    esc = [e for e in SCENARIOS if e[0] != TEST]
    X = np.vstack([geo[b] for b, _ in esc])
    Y = np.vstack([coef[e] for e in esc])
    grupo = np.concatenate([[b] * len(geo[b]) for b, _ in esc])

    filas = []
    for tr, va in LeaveOneGroupOut().split(X, Y, grupo):
        b = grupo[va][0]
        escala = Y[tr].std(0)                      # solo con los edificios de entrenamiento del pliegue
        preds = {n: m.fit(X[tr], Y[tr] / escala).predict(geo[b]) * escala for n, m in modelos().items()}
        for w in [w for bb, w in esc if bb == b]:
            # «propios»: cada zona con sus coeficientes, ajustados con sus mismos episodios (límite alcanzable)
            for n, e in errores(b, w, preds | {"propios": coef[b, w]}).items():
                filas.append({"modelo": n, "edificio": b, "clima": w} | e)
        print(f"  pliegue {b} medido", flush=True)

    pesos = np.array(json.loads(MODELO.read_text(encoding="utf-8"))["pesos"])
    for b, w in [e for e in SCENARIOS if e[0] == TEST]:
        filas.append({"modelo": "test_modelo_v2", "edificio": b, "clima": w} | errores(b, w, {"v2": geo[TEST] @ pesos})["v2"])

    d = pd.DataFrame(filas)
    d.to_csv(METRICS / "modelo_termico_prospectivo.csv", index=False, float_format="%.6f", lineterminator="\n")
    res = d.groupby("modelo")[["mae_K", "rmse_K", "mae_implicito_K", "mae_sin_cambio_K", "rmse_sin_cambio_K"]].mean()
    print(res.round(4).to_string())
    resumen = {m: {k: round(float(v), 5) for k, v in res.loc[m].items()} for m in res.index}
    resumen["nota"] = ("mae_K y rmse_K: predicción con la ecuación despejada (prospectiva). mae_implicito_K: residuo de la ecuación "
                       "con el calor calculado con la temperatura final, como en train_thermal.py.")
    (METRICS / "modelo_termico_prospectivo.json").write_text(json.dumps(resumen, indent=1, ensure_ascii=False) + "\n",
                                                             encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
