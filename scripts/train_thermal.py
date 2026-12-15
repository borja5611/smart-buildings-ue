"""Entrena el modelo térmico que usa la política v2 (models/termico_v2.json).

Paso 1. Para cada zona de los escenarios de entrenamiento se ajusta su ecuación con los
        8 episodios grabados (`gemelo.ajustar`): esos coeficientes son la "etiqueta".
Paso 2. Un modelo supervisado aprende a dar esos coeficientes a partir de la superficie y
        la fachada de la zona. Se comparan cuatro con validación cruzada por edificio
        (GroupKFold): media, regresión lineal, ridge y bosque aleatorio.
Paso 3. El error que importa es el de la temperatura: se mide el de la predicción a 5 min
        en cada edificio con los coeficientes predichos sin haberlo visto.

building_train_7 no interviene en nada de lo anterior; solo se informa de su error al final.

Uso: python scripts/train_thermal.py   (unos 3 minutos, no simula nada)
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

from sbue.gemelo import COLS, ajustar, cargar, matriz, regresores
from sbue.jobs import SCENARIOS
from sbue.paths import KIT_SCENARIOS, METRICS
from sbue.policy_v2 import MODELO, geometria, variables
from sbue.registry import ahora, repo_commit

TEST = "building_train_7"
VARIABLES = ("1", "1000/superficie", "fachada/superficie")


def modelos():
    return {
        "media": DummyRegressor(),
        "lineal": LinearRegression(fit_intercept=False),
        "ridge": make_pipeline(StandardScaler(), Ridge(alpha=1.0)),
        "bosque": RandomForestRegressor(300, min_samples_leaf=5, random_state=42, n_jobs=1),
    }


def error_temperatura(b, w, coef, politicas=("v1", "pid_water", "explorer")) -> np.ndarray:
    """(MAE del modelo, MAE de suponer que nada cambia) a 5 min, en K."""
    e, base = [], []
    for pol in politicas:
        _, om, obs, cont, disc, _ = cargar(b, w, pol)
        r = regresores(om, obs, cont, disc)
        for v in range(om.V):
            m, y = matriz(*r, v)
            e.append(np.abs(y - m @ coef[v]).mean())
            base.append(np.abs(y).mean())
    return np.array([np.mean(e), np.mean(base)])


def main() -> int:
    coef, geo = {}, {}
    for b, w in SCENARIOS:
        coef[b, w] = ajustar(b, w)
        if b not in geo:
            meta, om, *_ = cargar(b, w, "all_off")
            for k in ("floor_plan", "zone_map"):
                meta[k] = np.load(KIT_SCENARIOS / b / w / f"{k}.npy")
            geo[b] = variables(*geometria(meta, om))
        print(f"  ecuaciones de {b}/{w}", flush=True)
    esc = [e for e in SCENARIOS if e[0] != TEST]
    X = np.vstack([geo[b] for b, _ in esc])
    Y = np.vstack([coef[e] for e in esc])
    grupo = np.concatenate([[b] * len(geo[b]) for b, _ in esc])
    escala = Y.std(0)

    filas = []
    for nombre, m in modelos().items():
        for tr, va in LeaveOneGroupOut().split(X, Y, grupo):
            b = grupo[va][0]
            m.fit(X[tr], Y[tr] / escala)
            pred = m.predict(geo[b]) * escala
            for w in [w for bb, w in esc if bb == b]:
                mae, base = error_temperatura(b, w, pred)
                filas.append((nombre, b, w, mae, base, np.abs(
                    pred[:, 0] / coef[b, w][:, 0] - 1).mean()))
        print(f"  {nombre}: {np.mean([f[3] for f in filas if f[0] == nombre]):.4f} K", flush=True)
    d = pd.DataFrame(filas, columns=["modelo", "edificio", "clima", "mae_K", "mae_sin_cambio_K",
                                     "error_rel_k"])
    propio = np.mean([error_temperatura(b, w, coef[b, w])[0] for b, w in esc])
    d.to_csv(METRICS / "modelo_termico_cv.csv", index=False, float_format="%.5f",
             lineterminator="\n")
    res = d.groupby("modelo")[["mae_K", "mae_sin_cambio_K", "error_rel_k"]].mean().sort_values("mae_K")
    print(res.round(4).to_string())
    print(f"Con los coeficientes propios de cada zona (límite alcanzable): {propio:.4f} K")

    # Se entrega la lineal: es la que la política evalúa con un producto de matrices.
    final = LinearRegression(fit_intercept=False).fit(X, Y / escala)
    pesos = (final.coef_ * escala[:, None]).T
    test = np.mean([error_temperatura(b, w, geo[TEST] @ pesos)
                    for b, w in SCENARIOS if b == TEST], axis=0)
    print(f"Edificio de test {TEST}: {test[0]:.4f} K frente a {test[1]:.4f} K sin modelo")
    MODELO.parent.mkdir(exist_ok=True)
    MODELO.write_text(json.dumps({
        "descripcion": "coeficientes por zona = variables @ pesos (ver sbue/gemelo.py)",
        "columnas": COLS, "variables": VARIABLES, "pesos": pesos.round(6).tolist(),
        "media": Y.mean(0).round(6).tolist(),
        "entrenado_con": sorted(set(grupo)), "cv_mae_K": round(float(res.loc["lineal", "mae_K"]), 4),
        "test_edificio": TEST, "test_mae_K": round(float(test[0]), 4),
        "test_mae_sin_modelo_K": round(float(test[1]), 4),
        "commit": repo_commit(), "fecha": ahora()}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Modelo guardado en {MODELO}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
