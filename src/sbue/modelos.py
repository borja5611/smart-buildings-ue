"""Modelos de predicción (P4): referencias, catálogo, validación por edificio, búsqueda y guardado.

Los notebooks 08 y 09 solo llaman a estas funciones, enseñan las tablas y las comentan.
Todo se valida dejando fuera un edificio entero cada vez: el uso real es un edificio que el
modelo no conoce.
"""

import datetime as dt
import hashlib
import json
import os
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.ensemble import (HistGradientBoostingClassifier, HistGradientBoostingRegressor,
                              RandomForestClassifier, RandomForestRegressor)
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (accuracy_score, average_precision_score, f1_score, fbeta_score,
                             mean_absolute_error, precision_score, r2_score, recall_score,
                             roc_auc_score, root_mean_squared_error)
from sklearn.model_selection import GridSearchCV, GroupKFold, RandomizedSearchCV
from sklearn.neural_network import MLPClassifier, MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from threadpoolctl import threadpool_limits

from sbue.features import FISICAS, construir_features, make_preprocessor
from sbue.paths import DATA_SAMPLE, REPO_ROOT

SEED = 42
NJOBS = max(1, min(int(os.environ.get("SBUE_NJOBS", "4")), 8))
_LIMITE_HILOS = threadpool_limits(limits=NJOBS)  # también para el gradient boosting y la red
DATA_AMPLIADO = REPO_ROOT / "data" / "ampliado"
MODELS = REPO_ROOT / "models"
MAX_MB = 50

# Momento de predecir: al principio del paso t, con las órdenes de t ya decididas (o como candidatas que se
# quieren probar) y antes de aplicarlas. Estas dos variables se miden mientras se ejecuta el paso, así que en
# ese momento todavía no se conocen: no entran en los modelos (decisión D68).
POSTERIORES = ("ahu_supply_temp_c", "supply_minus_zone_c")
# Órdenes del paso t. Sin ellas, el modelo predice antes de decidir qué hacer (experimento del notebook 08).
ORDENES = ("damper_cmd_frac", "reheat_cmd_frac", "ahu_on_cmd", "ahu_sat_cmd_c", "ahu_pressure_cmd_frac",
           "ahu_recirc_cmd_frac", "hw_pump_cmd", "hw_temp_cmd_c")

# De más sencillo a menos. El gradient boosting va antes que el bosque porque ocupa menos,
# predice más rápido y se regula solo con la parada temprana.
SENCILLEZ = ("lineal", "arbol", "hgb", "bosque", "mlp")

METRICAS = {"regresion": ("mae", "rmse", "r2"),
            "clasificacion": ("accuracy", "precision", "recall", "f1", "roc_auc", "ap")}

# Rejilla del gradient boosting, fijada antes de ver ningún resultado.
REJILLA_HGB = {
    "learning_rate": [0.03, 0.05, 0.1, 0.2],      # cuánto corrige cada árbol
    "max_leaf_nodes": [31, 63, 127, 255],         # complejidad de cada árbol
    "min_samples_leaf": [20, 50, 100, 200],       # más alto, menos sobreajuste
    "l2_regularization": [0, 0.1, 1, 10],         # penaliza hojas extremas
    "max_iter": [300, 600],                       # máximo de árboles
}
PARADA_HGB = {"early_stopping": True, "validation_fraction": 0.1, "n_iter_no_change": 20}
REJILLA_LINEAL = {"regresion": {"modelo__alpha": [0.01, 0.1, 1, 10, 100]},
                  "clasificacion": {"modelo__C": [0.01, 0.1, 1, 10]}}


# --------------------------------------------------------------------------- datos

def cargar(nombre: str, rapido: bool = False) -> pd.DataFrame:
    """Lee una muestra de `data/sample` o `data/ampliado`.

    Con `rapido=True` se queda con los episodios de dos climas por edificio. Así se conserva
    la estructura por episodio y siguen estando todos los edificios para la validación.
    """
    ruta = next(c / f"{nombre}.parquet" for c in (DATA_SAMPLE, DATA_AMPLIADO)
                if (c / f"{nombre}.parquet").exists())
    df = pd.read_parquet(ruta)
    if rapido:
        climas = (df[["building", "weather"]].astype(str).drop_duplicates()
                  .sort_values(["building", "weather"]).groupby("building").head(2))
        claves = set(map(tuple, climas.to_numpy()))
        pares = zip(df["building"].astype(str), df["weather"].astype(str))
        df = df[[p in claves for p in pares]]
    return df.reset_index(drop=True)


def preparar(df: pd.DataFrame, con_fisicas: bool = True, df_estatica: pd.DataFrame | None = None,
             con_posteriores: bool = False):
    """Devuelve `X, y_reg, y_cls, grupos, meta, cls_ok`.

    `cls_ok` marca las filas con objetivo de clasificación (falta en la última hora de cada
    episodio). Con `con_fisicas=False` se quitan las cuatro variables del aire enviado antes.
    Las variables de `POSTERIORES` se quitan siempre, salvo con `con_posteriores=True`, que solo
    sirve para medir cuánto cambiaba el resultado con ellas.
    """
    X, y_reg, y_cls, grupos, meta = construir_features(df, df_estatica)
    if not con_posteriores:
        X = X.drop(columns=[c for c in POSTERIORES if c in X.columns])
    if not con_fisicas:
        X = X.drop(columns=[c for c in FISICAS if c in X.columns])
    return X, y_reg, y_cls, grupos, meta, y_cls.notna()


def submuestra_por_episodio(df: pd.DataFrame, filas: int) -> pd.DataFrame:
    """La misma proporción de filas de cada episodio, hasta unas `filas` en total."""
    if filas >= len(df):
        return df
    return (df.groupby("episode_id", observed=True, group_keys=False)
            .sample(frac=filas / len(df), random_state=SEED))


# ---------------------------------------------------------------------- referencias

def referencia_regresion(y) -> np.ndarray:
    """«Nada cambia»: la temperatura sigue igual dentro de 5 minutos."""
    return np.zeros(len(y), dtype="float32")


def referencia_clasificacion(X: pd.DataFrame, meta: pd.DataFrame | None = None) -> np.ndarray:
    """Persistencia: la zona seguirá fuera de la banda si ahora lo está."""
    origen = X if "dist_to_band_c" in X.columns else meta
    return (origen["dist_to_band_c"].to_numpy() != 0).astype("int8")


# ------------------------------------------------------------------------- catálogo

def _con_escalado(columnas, modelo) -> Pipeline:
    return Pipeline([("pre", make_preprocessor(columnas)), ("modelo", modelo)])


def hgb(tarea: str, **parametros):
    """Gradient boosting por histogramas, con parada temprana si se piden los parámetros de la búsqueda."""
    clase = HistGradientBoostingRegressor if tarea == "regresion" else HistGradientBoostingClassifier
    return clase(random_state=SEED, **parametros)


def catalogo_regresion(columnas) -> dict:
    """Cinco modelos para `dT_next`, con hiperparámetros fijados de antemano."""
    red = dict(hidden_layer_sizes=(64, 32), alpha=1e-4, batch_size=512, learning_rate_init=1e-3,
               max_iter=60, early_stopping=True, n_iter_no_change=8, random_state=SEED)
    return {
        "lineal": _con_escalado(columnas, Ridge(alpha=1.0)),
        "arbol": DecisionTreeRegressor(max_depth=10, min_samples_leaf=50, random_state=SEED),
        "bosque": RandomForestRegressor(n_estimators=100, min_samples_leaf=5, max_features=0.5,
                                        n_jobs=NJOBS, random_state=SEED),
        "hgb": hgb("regresion"),
        "mlp": _con_escalado(columnas, MLPRegressor(**red)),
    }


def catalogo_clasificacion(columnas) -> dict:
    """Los mismos cinco para `out_of_band_next_1h`."""
    red = dict(hidden_layer_sizes=(64, 32), alpha=1e-4, batch_size=512, learning_rate_init=1e-3,
               max_iter=60, early_stopping=True, n_iter_no_change=8, random_state=SEED)
    return {
        "lineal": _con_escalado(columnas, LogisticRegression(C=1.0, max_iter=1000)),
        "arbol": DecisionTreeClassifier(max_depth=10, min_samples_leaf=50, random_state=SEED),
        "bosque": RandomForestClassifier(n_estimators=100, min_samples_leaf=5, max_features=0.5,
                                         n_jobs=NJOBS, random_state=SEED),
        "hgb": hgb("clasificacion"),
        "mlp": _con_escalado(columnas, MLPClassifier(**red)),
    }


# ------------------------------------------------------------------------- métricas

def metricas(tarea: str, y, pred, umbral: float = 0.5) -> dict:
    """Métricas de una predicción. En clasificación, `pred` es la probabilidad de la clase 1."""
    y, pred = np.asarray(y), np.asarray(pred, dtype="float64")
    if tarea == "regresion":
        return {"mae": mean_absolute_error(y, pred), "rmse": root_mean_squared_error(y, pred),
                "r2": r2_score(y, pred)}
    y = y.astype(int)
    clase = (pred >= umbral).astype(int)
    dos_clases = len(np.unique(y)) == 2
    return {"accuracy": accuracy_score(y, clase),
            "precision": precision_score(y, clase, zero_division=0),
            "recall": recall_score(y, clase, zero_division=0),
            "f1": f1_score(y, clase, zero_division=0),
            "roc_auc": roc_auc_score(y, pred) if dos_clases else np.nan,
            "ap": average_precision_score(y, pred) if dos_clases else np.nan}


def predecir(modelo, X, tarea: str) -> np.ndarray:
    """Predicción de regresión, o probabilidad de la clase 1."""
    return modelo.predict(X) if tarea == "regresion" else modelo.predict_proba(X)[:, 1]


def pliegues(grupos, n: int | None = None) -> list:
    """Un pliegue por edificio: ningún edificio está a la vez en entrenamiento y validación."""
    grupos = np.asarray(grupos)
    n = n or len(np.unique(grupos))
    return list(GroupKFold(n_splits=n).split(np.zeros(len(grupos)), groups=grupos))


def _resumen(nombre: str, por_edificio: list, tarea: str) -> dict:
    t = pd.DataFrame(por_edificio)
    fila = {"modelo": nombre}
    for m in METRICAS[tarea]:
        fila[m] = t[m].mean()
        fila[f"{m}_desv"] = t[m].std(ddof=0)
        if f"{m}_train" in t:
            fila[f"{m}_train"] = t[f"{m}_train"].mean()
    fila["ajuste_s"] = t["ajuste_s"].mean() if "ajuste_s" in t else 0.0
    return fila


def medir(nombre: str, modelo, X: pd.DataFrame, y: pd.Series, grupos, tarea: str):
    """Valida `modelo` dejando fuera un edificio cada vez.

    Devuelve `(resumen, por_edificio, oof)`: la media y la desviación entre edificios de cada
    métrica, con su valor en entrenamiento; el detalle por edificio; y la predicción de cada
    fila hecha por el modelo que no vio su edificio.
    """
    grupos = np.asarray(grupos)
    oof = pd.Series(np.nan, index=X.index, dtype="float64")
    por_edificio = []
    for tr, va in pliegues(grupos):
        m = clone(modelo)
        t0 = time.perf_counter()
        m.fit(X.iloc[tr], y.iloc[tr])
        ajuste = time.perf_counter() - t0
        pred = predecir(m, X.iloc[va], tarea)
        oof.iloc[va] = pred
        fila = {"modelo": nombre, "edificio": grupos[va][0], "n": len(va), "ajuste_s": ajuste}
        fila |= metricas(tarea, y.iloc[va], pred)
        fila |= {f"{k}_train": v for k, v in
                 metricas(tarea, y.iloc[tr], predecir(m, X.iloc[tr], tarea)).items()}
        por_edificio.append(fila)
    return _resumen(nombre, por_edificio, tarea), por_edificio, oof


def medir_referencia(nombre: str, pred, y: pd.Series, grupos, tarea: str):
    """Lo mismo para una predicción fija, sin entrenar nada."""
    grupos, pred = np.asarray(grupos), np.asarray(pred, dtype="float64")
    por_edificio = []
    for _, va in pliegues(grupos):
        por_edificio.append({"modelo": nombre, "edificio": grupos[va][0], "n": len(va)}
                            | metricas(tarea, y.iloc[va], pred[va]))
    return _resumen(nombre, por_edificio, tarea), por_edificio


# ------------------------------------------------------------------------- búsqueda

def _puntuacion(tarea: str) -> str:
    return "neg_mean_absolute_error" if tarea == "regresion" else "roc_auc"


def tabla_busqueda(busqueda, n: int = 10) -> pd.DataFrame:
    """Los `n` mejores intentos de una búsqueda, con validación y entrenamiento."""
    r = pd.DataFrame(busqueda.cv_results_)
    signo = -1 if busqueda.scoring.startswith("neg_") else 1
    t = pd.DataFrame(r["params"].tolist()).rename(columns=lambda c: c.replace("modelo__", ""))
    t["validacion"] = signo * r["mean_test_score"]
    t["desviacion"] = r["std_test_score"]
    t["entrenamiento"] = signo * r["mean_train_score"]
    t["ajuste_s"] = r["mean_fit_time"]
    t["puesto"] = r["rank_test_score"]
    return t.sort_values("puesto").head(n).reset_index(drop=True)


def buscar_hgb(X, y, grupos, tarea: str, n_iter: int, rapido: bool = False, n_pliegues=None):
    """Búsqueda aleatoria del gradient boosting sobre `REJILLA_HGB`, validando por edificio."""
    grupos = np.asarray(grupos)
    busqueda = RandomizedSearchCV(
        hgb(tarea, **PARADA_HGB), REJILLA_HGB, n_iter=3 if rapido else n_iter,
        cv=GroupKFold(n_splits=n_pliegues or len(np.unique(grupos))), scoring=_puntuacion(tarea),
        random_state=SEED, n_jobs=1, return_train_score=True, refit=True)
    return busqueda.fit(X, y, groups=grupos)


def buscar_lineal(X, y, grupos, tarea: str):
    """Búsqueda en rejilla de la regularización del modelo lineal."""
    grupos = np.asarray(grupos)
    base = Ridge() if tarea == "regresion" else LogisticRegression(max_iter=1000)
    busqueda = GridSearchCV(
        _con_escalado(X.columns, base), REJILLA_LINEAL[tarea],
        cv=GroupKFold(n_splits=len(np.unique(grupos))), scoring=_puntuacion(tarea),
        n_jobs=1, return_train_score=True, refit=True)
    return busqueda.fit(X, y, groups=grupos)


def cv_anidada_hgb(X, y, grupos, tarea: str, n_iter: int = 8, meta=None, mitad: bool = False,
                   referencia: dict | None = None):
    """Validación cruzada anidada: la búsqueda se repite dentro de cada pliegue exterior.

    El edificio exterior no interviene en la elección de parámetros, así que su error dice si
    la búsqueda ha sobreajustado la validación. Con `mitad=True` usa la mitad de los episodios
    de cada edificio, para acortar. Con `referencia` (parámetros fijos, los de la búsqueda
    normal) mide además esos parámetros en los mismos pliegues y con los mismos datos: es la
    cifra con la que se puede comparar el error exterior.
    """
    grupos = np.asarray(grupos)
    if mitad:
        episodios = meta[["building", "episode_id"]].astype(str).drop_duplicates()
        elegidos = set(episodios.groupby("building").sample(frac=0.5, random_state=SEED)["episode_id"])
        dentro = meta["episode_id"].astype(str).isin(elegidos).to_numpy()
        X, y, grupos = X[dentro], y[dentro], grupos[dentro]
    filas = []
    for tr, va in pliegues(grupos):
        b = buscar_hgb(X.iloc[tr], y.iloc[tr], grupos[tr], tarea, n_iter)
        m = metricas(tarea, y.iloc[va], predecir(b.best_estimator_, X.iloc[va], tarea))
        clave = "mae" if tarea == "regresion" else "roc_auc"
        signo = -1 if tarea == "regresion" else 1
        fila = {"edificio": grupos[va][0], "n": len(va), f"{clave}_exterior": m[clave],
                f"{clave}_interior": signo * b.best_score_}
        if referencia is not None:
            fijo = hgb(tarea, **PARADA_HGB, **referencia).fit(X.iloc[tr], y.iloc[tr])
            fila[f"{clave}_referencia"] = metricas(tarea, y.iloc[va], predecir(fijo, X.iloc[va], tarea))[clave]
        filas.append(fila | {"parametros": json.dumps(b.best_params_, sort_keys=True)})
    return pd.DataFrame(filas)


def curva_validacion_hgb(X, y, grupos, mejores: dict, param: str = "max_leaf_nodes",
                         valores=(7, 15, 31, 63, 127, 255), tarea: str = "regresion"):
    """Error en entrenamiento y en validación al cambiar un solo parámetro."""
    filas = []
    for v in valores:
        resumen, _, _ = medir(f"{param}={v}", hgb(tarea, **PARADA_HGB, **(mejores | {param: v})),
                              X, y, grupos, tarea)
        filas.append({param: v} | {k: resumen[k] for k in resumen if k != "modelo"})
    return pd.DataFrame(filas)


def curva_aprendizaje(modelo, df_ampliado, df_validacion, tamanos=(30_000, 100_000, 300_000, 1_000_000),
                      tarea: str = "regresion"):
    """Error en edificios no vistos según cuántas filas se usan para entrenar."""
    Xv, yv_reg, yv_cls, _, _, ok = preparar(df_validacion)
    Xv, yv = (Xv, yv_reg) if tarea == "regresion" else (Xv[ok], yv_cls[ok].astype(int))
    filas = []
    for n in tamanos:
        X, y_reg, y_cls, _, _, ok = preparar(submuestra_por_episodio(df_ampliado, n))
        X, y = (X, y_reg) if tarea == "regresion" else (X[ok], y_cls[ok].astype(int))
        t0 = time.perf_counter()
        m = clone(modelo).fit(X, y)
        filas.append({"filas": len(X), "ajuste_s": time.perf_counter() - t0}
                     | metricas(tarea, yv, predecir(m, Xv, tarea)))
    return pd.DataFrame(filas)


def importancia(modelo, X_val, y_val, n: int = 50_000, repeticiones: int = 5,
                tarea: str = "regresion") -> pd.DataFrame:
    """Importancia por permutación en un edificio que el modelo no ha visto."""
    Xm = X_val.sample(min(n, len(X_val)), random_state=SEED)
    r = permutation_importance(modelo, Xm, y_val.loc[Xm.index], n_repeats=repeticiones,
                               random_state=SEED, scoring=_puntuacion(tarea), n_jobs=1)
    return (pd.DataFrame({"variable": X_val.columns, "descripcion": [DESCRIPCION.get(c, c) for c in X_val.columns],
                          "importancia": r.importances_mean, "desviacion": r.importances_std})
            .sort_values("importancia", ascending=False).reset_index(drop=True))


# Qué es cada variable, para tablas y figuras.
DESCRIPCION = {
    "aire_prev_c": "Efecto esperado del aire del paso anterior",
    "aire_prev2_c": "Efecto esperado del aire de dos pasos antes",
    "caudal_prev_w_k": "Caudal de aire del paso anterior",
    "superficie_m2": "Superficie de la zona",
    "outside_temp_c": "Temperatura exterior",
    "zone_temp_c": "Temperatura de la zona",
    "band_low_c": "Límite inferior de la banda",
    "band_high_c": "Límite superior de la banda",
    "dist_to_band_c": "Distancia a la banda de confort",
    "delta_out_c": "Diferencia entre exterior y zona",
    "occupants": "Personas en el edificio",
    "hour_sin": "Hora del día (seno)",
    "hour_cos": "Hora del día (coseno)",
    "dow_sin": "Día de la semana (seno)",
    "dow_cos": "Día de la semana (coseno)",
    "damper_obs_frac": "Posición real de la compuerta",
    "reheat_obs_frac": "Recalentamiento real",
    "damper_cmd_frac": "Compuerta pedida",
    "reheat_cmd_frac": "Recalentamiento pedido",
    "ahu_sat_cmd_c": "Consigna de impulsión",
    "ahu_pressure_cmd_frac": "Presión pedida a la climatizadora",
    "ahu_recirc_cmd_frac": "Recirculación pedida",
    "ahu_supply_temp_c": "Temperatura de impulsión",
    "hw_temp_cmd_c": "Consigna del agua caliente",
    "supply_minus_zone_c": "Diferencia entre impulsión y zona",
    "ahu_zone_count": "Zonas de la climatizadora",
    "zone_temp_lag1_c": "Temperatura de la zona 5 min antes",
    "zone_temp_lag3_c": "Temperatura de la zona 15 min antes",
    "dT_prev": "Cambio de temperatura en el paso anterior",
    "comfort_now": "Horario de confort ahora",
    "comfort_soon": "Horario de confort dentro de una hora",
    "is_weekday": "Día laborable",
    "ahu_on_cmd": "Climatizadora en marcha",
    "hw_pump_cmd": "Bomba de agua caliente en marcha",
    "passive_drift_c_per_h": "Deriva sin climatizar",
    "passive_coupling": "Acoplamiento con el exterior",
    "drift_std": "Variabilidad de la deriva",
}


# -------------------------------------------------------------------------- elección

def familia(nombre: str) -> str:
    """«hgb_ajustado» y «hgb» son el mismo tipo de modelo."""
    return nombre.split("_")[0]


def elegir(resumen: pd.DataFrame, metrica: str, menor_es_mejor: bool = True, tolerancia: float = 0.05):
    """Aplica la regla de elección y devuelve `(nombre, motivo)`.

    Gana el de mejor media en la validación por edificio. Pero si otro más sencillo queda a
    menos de una desviación entre edificios, o a menos del 5 %, se elige el más sencillo.
    """
    t = resumen[resumen["modelo"].map(familia).isin(SENCILLEZ)].copy()
    t["familia"] = t["modelo"].map(familia)
    signo = 1 if menor_es_mejor else -1
    t["orden"] = signo * t[metrica]
    mejor = t.loc[t["orden"].idxmin()]
    margen = max(mejor[f"{metrica}_desv"], tolerancia * abs(mejor[metrica]))
    for f in SENCILLEZ[:SENCILLEZ.index(mejor["familia"])]:
        candidatos = t[t["familia"] == f]
        if candidatos.empty:
            continue
        c = candidatos.loc[candidatos["orden"].idxmin()]
        if abs(c[metrica] - mejor[metrica]) < margen:
            return c["modelo"], (f"{c['modelo']} queda a {abs(c[metrica] - mejor[metrica]):.4f} del mejor "
                                 f"({mejor['modelo']}), dentro del margen de {margen:.4f}, y es más sencillo")
    return mejor["modelo"], f"{mejor['modelo']} tiene la mejor media y ningún modelo más sencillo se le acerca"


def umbral_f2(y, prob, umbrales=None) -> pd.DataFrame:
    """Precisión, recall, F1 y F2 para cada umbral. El elegido es el de mayor F2."""
    y, prob = np.asarray(y).astype(int), np.asarray(prob)
    filas = []
    for u in (np.round(np.arange(0.05, 0.96, 0.01), 2) if umbrales is None else umbrales):
        clase = (prob >= u).astype(int)
        filas.append({"umbral": float(u), "precision": precision_score(y, clase, zero_division=0),
                      "recall": recall_score(y, clase, zero_division=0),
                      "f1": f1_score(y, clase, zero_division=0),
                      "f2": fbeta_score(y, clase, beta=2, zero_division=0)})
    return pd.DataFrame(filas)


# --------------------------------------------------------------------------- guardado

def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def guardar_modelo(modelo, nombre: str, metadatos: dict, carpeta: Path = MODELS) -> Path:
    """Guarda el modelo comprimido y anota en `p4_modelos.json` cómo se obtuvo."""
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{nombre}.joblib"
    joblib.dump(modelo, ruta, compress=3)
    mb = ruta.stat().st_size / 1024**2
    if mb >= MAX_MB:
        ruta.unlink()
        raise ValueError(f"{nombre} ocupa {mb:.0f} MB; el máximo es {MAX_MB}")
    indice = carpeta / "p4_modelos.json"
    registro = json.loads(indice.read_text(encoding="utf-8")) if indice.exists() else {}
    registro[nombre] = metadatos | {"fichero": ruta.name, "mb": round(mb, 2), "sha256": sha256(ruta),
                                    "sklearn": sklearn.__version__,
                                    "fecha": dt.datetime.now().isoformat(timespec="seconds")}
    indice.write_text(json.dumps(registro, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
                      encoding="utf-8", newline="\n")
    return ruta
