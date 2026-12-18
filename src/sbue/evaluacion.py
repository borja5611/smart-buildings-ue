"""Evaluación (P5): grupos de zonas, anomalías, deriva, análisis de errores y sello del test.

Lo usa el notebook 09. Nada de aquí ajusta un modelo de predicción con datos de test.
"""

import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from scipy.stats import ks_2samp
from sklearn.base import clone
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.ensemble import IsolationForest
from sklearn.metrics import adjusted_rand_score, confusion_matrix, silhouette_score
from sklearn.preprocessing import StandardScaler

from sbue.modelos import (SEED, metricas, pliegues, predecir, preparar, referencia_clasificacion,
                          referencia_regresion, sha256)

FIRMA = ["passive_drift_c_per_h", "passive_coupling", "drift_std"]
TRAMOS_DT = [0, 0.1, 0.5, 2, 5, np.inf]
ETIQUETAS_DT = ["menos de 0,1", "0,1 a 0,5", "0,5 a 2", "2 a 5", "más de 5"]
EDIFICIOS_NUEVOS_TEST = ("building_0513", "building_0521")


# ------------------------------------------------------------------ no supervisado

def kmeans_barrido(Z, ks=range(2, 9)) -> pd.DataFrame:
    """Inercia (codo) y silueta para cada número de grupos."""
    filas = []
    for k in ks:
        km = KMeans(k, n_init=10, random_state=SEED).fit(Z)
        filas.append({"k": k, "inercia": km.inertia_, "silueta": silhouette_score(Z, km.labels_)})
    return pd.DataFrame(filas)


def ward(Z, k: int, etiquetas_kmeans=None):
    """Agrupamiento jerárquico de Ward y su coincidencia con K-means (índice de Rand ajustado)."""
    etiquetas = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(Z)
    ari = None if etiquetas_kmeans is None else adjusted_rand_score(etiquetas_kmeans, etiquetas)
    return etiquetas, ari


def perfil_grupos(df: pd.DataFrame, etiquetas, cols=FIRMA) -> pd.DataFrame:
    """Media y desviación de cada variable, y número de zonas, por grupo."""
    t = df[list(cols)].assign(grupo=np.asarray(etiquetas))
    perfil = t.groupby("grupo")[list(cols)].agg(["mean", "std"])
    perfil.columns = [f"{c}_{'media' if e == 'mean' else 'desv'}" for c, e in perfil.columns]
    return perfil.assign(zonas=t.groupby("grupo").size()).reset_index()


def anomalias(Z, contamination: float = 0.03):
    """Zonas raras con *isolation forest*. Devuelve `(es_anomala, puntuacion, detector)`."""
    detector = IsolationForest(contamination=contamination, random_state=SEED).fit(Z)
    return detector.predict(Z) == -1, -detector.score_samples(Z), detector


def grupo_en_pliegue(df_train: pd.DataFrame, df_val: pd.DataFrame, firma: pd.DataFrame, k: int):
    """Grupo de cada zona como variable, sin mirar los edificios de validación.

    La escala y los centros se ajustan solo con las zonas de los edificios de entrenamiento
    del pliegue; a las de validación se les asigna el grupo más cercano. Devuelve dos tablas
    de indicadores (`grupo_0`, `grupo_1`…), una por conjunto, con el índice de sus filas.
    """
    firma = firma.assign(building=firma["building"].astype(str), vav_id=firma["vav_id"].astype(str))
    de_train = firma["building"].isin(set(df_train["building"].astype(str)))
    escala = StandardScaler().fit(firma.loc[de_train, FIRMA])
    km = KMeans(k, n_init=10, random_state=SEED).fit(escala.transform(firma.loc[de_train, FIRMA]))
    firma = firma.assign(grupo=km.predict(escala.transform(firma[FIRMA])))

    def indicadores(df):
        claves = df[["building", "vav_id"]].astype(str)
        g = claves.merge(firma[["building", "vav_id", "grupo"]], how="left",
                         on=["building", "vav_id"], validate="many_to_one")["grupo"].to_numpy()
        return pd.DataFrame({f"grupo_{i}": (g == i).astype("int8") for i in range(k)}, index=df.index)

    return indicadores(df_train), indicadores(df_val)


def medir_con_grupo(nombre: str, modelo, X, y, grupos, meta, firma, k: int, tarea: str = "regresion"):
    """Validación por edificio añadiendo el grupo de la zona, calculado dentro de cada pliegue."""
    grupos = np.asarray(grupos)
    filas = []
    for tr, va in pliegues(grupos):
        g_tr, g_va = grupo_en_pliegue(meta.iloc[tr], meta.iloc[va], firma, k)
        m = clone(modelo).fit(X.iloc[tr].join(g_tr), y.iloc[tr])
        filas.append({"modelo": nombre, "edificio": grupos[va][0], "n": len(va)}
                     | metricas(tarea, y.iloc[va], predecir(m, X.iloc[va].join(g_va), tarea)))
    return pd.DataFrame(filas)


def bootstrap_media(valores, n: int = 1000, nivel: float = 0.95) -> tuple:
    """Media e intervalo de confianza por remuestreo."""
    x = np.asarray(valores, dtype="float64")
    rng = np.random.default_rng(SEED)
    medias = x[rng.integers(0, len(x), size=(n, len(x)))].mean(axis=1)
    bajo, alto = np.quantile(medias, [(1 - nivel) / 2, (1 + nivel) / 2])
    return float(x.mean()), float(bajo), float(alto)


# ---------------------------------------------------------------------------- deriva

def deriva(X_ref: pd.DataFrame, X_nuevo: pd.DataFrame, cols) -> pd.DataFrame:
    """Cuánto cambia cada variable entre dos conjuntos.

    Diferencia de medias en desviaciones típicas, y estadístico de Kolmogórov-Smirnov sobre
    20.000 filas de cada lado (0 = misma distribución, 1 = no se solapan).
    """
    filas = []
    for c in cols:
        a, b = X_ref[c].astype("float64"), X_nuevo[c].astype("float64")
        comun = np.sqrt((a.var() + b.var()) / 2)
        ks = ks_2samp(a.sample(min(20_000, len(a)), random_state=SEED),
                      b.sample(min(20_000, len(b)), random_state=SEED)).statistic
        filas.append({"variable": c, "media_ref": a.mean(), "media_nuevo": b.mean(),
                      "dif_estandarizada": (b.mean() - a.mean()) / comun if comun > 0 else 0.0,
                      "ks": ks})
    return pd.DataFrame(filas)


# ------------------------------------------------------------------------- métricas

def metricas_regresion(y, pred) -> dict:
    """MAE, RMSE y R²."""
    return metricas("regresion", y, pred)


def metricas_clasificacion(y, prob, umbral: float = 0.5) -> dict:
    """Acierto, precisión, recall, F1, área ROC, precisión media y matriz de confusión."""
    y = np.asarray(y).astype(int)
    vn, fp, fn, vp = confusion_matrix(y, (np.asarray(prob) >= umbral).astype(int), labels=[0, 1]).ravel()
    return metricas("clasificacion", y, prob, umbral) | {
        "umbral": umbral, "vn": int(vn), "fp": int(fp), "fn": int(fn), "vp": int(vp)}


def segmento(meta: pd.DataFrame) -> pd.Series:
    """Tipo de caso de cada fila de evaluación: qué es nuevo, el edificio, el clima o los dos."""
    nuevo = meta["building"].astype(str).isin(EDIFICIOS_NUEVOS_TEST).to_numpy()
    clima = meta["weather"] if "weather" in meta else meta["station"]
    minneapolis = clima.astype(str).str.startswith("minneapolis").to_numpy()
    return pd.Series(np.select(
        [nuevo & minneapolis, nuevo & ~minneapolis, ~nuevo & minneapolis],
        ["edificio y clima nuevos", "edificio nuevo, clima conocido", "edificio conocido, clima nuevo"],
        default="edificio de test del kit"), index=meta.index, name="segmento")


def evaluar(df: pd.DataFrame, modelos: dict, umbral: float, conjunto: str, segmentos=None) -> dict:
    """Evalúa modelos ya entrenados en un conjunto, por segmento y junto a las referencias.

    `modelos` es `{nombre: (regresor, clasificador)}`. `segmentos` es una función que da el
    segmento de cada fila a partir de `meta`; sin ella, todo el conjunto es un solo segmento.
    Devuelve las tablas `regresion` y `clasificacion` y, en `pred`, las predicciones fila a
    fila con lo necesario para analizar los errores.
    """
    X, y_reg, y_cls, _, meta, ok = preparar(df)
    seg = pd.Series(conjunto, index=meta.index) if segmentos is None else segmentos(meta)
    pred = meta[["building", "station", "weather", "policy", "episode_id", "vav_id", "step"]].assign(
        conjunto=conjunto, segmento=seg.to_numpy(), ahu_on_cmd=X["ahu_on_cmd"].to_numpy(),
        comfort_now=X["comfort_now"].to_numpy(), dist_to_band_c=X["dist_to_band_c"].to_numpy(),
        y_reg=y_reg.to_numpy(), y_cls=y_cls.to_numpy())
    persistencia = referencia_clasificacion(X)
    for nombre, (regresor, clasificador) in modelos.items():
        pred[f"pred_{nombre}"] = regresor.predict(X)
        pred[f"prob_{nombre}"] = clasificador.predict_proba(X)[:, 1]
    filas_reg, filas_cls = [], []
    for s in ["todo", *pd.unique(seg)] if seg.nunique() > 1 else [conjunto]:
        m = np.ones(len(pred), dtype=bool) if s in ("todo", conjunto) else (seg == s).to_numpy()
        base = {"conjunto": conjunto, "segmento": s}
        y = y_reg[m]
        filas_reg.append(base | {"modelo": "nada cambia", "n": int(m.sum())}
                         | metricas_regresion(y, referencia_regresion(y)))
        for nombre in modelos:
            filas_reg.append(base | {"modelo": nombre, "n": int(m.sum())}
                             | metricas_regresion(y, pred.loc[m, f"pred_{nombre}"]))
        mc = m & ok.to_numpy()
        yc = y_cls[mc].astype(int)
        fijas = {"siempre sí": np.ones(mc.sum()), "persistencia": persistencia[mc]}
        for nombre, p in fijas.items():
            filas_cls.append(base | {"modelo": nombre, "n": int(mc.sum())} | metricas_clasificacion(yc, p, 0.5))
        for nombre in modelos:
            for u in dict.fromkeys((0.5, umbral)):
                filas_cls.append(base | {"modelo": nombre, "n": int(mc.sum())}
                                 | metricas_clasificacion(yc, pred.loc[mc, f"prob_{nombre}"], u))
    return {"regresion": pd.DataFrame(filas_reg), "clasificacion": pd.DataFrame(filas_cls), "pred": pred}


def errores_por_corte(meta: pd.DataFrame, y, pred, X: pd.DataFrame | None = None) -> pd.DataFrame:
    """Error medio y número de filas en cada corte: política, ciudad, climatizadora, tamaño del
    cambio, horario de confort y segmento de evaluación."""
    y, pred = np.asarray(y, dtype="float64"), np.asarray(pred, dtype="float64")
    t = pd.DataFrame({"error": np.abs(y - pred), "referencia": np.abs(y),
                      "politica": meta["policy"].astype(str).to_numpy(),
                      "ciudad": meta["station"].astype(str).to_numpy(),
                      "cambio_real_c": pd.cut(np.abs(y), TRAMOS_DT, labels=ETIQUETAS_DT, right=False)})
    X = meta if X is None and "ahu_on_cmd" in meta else X
    if X is not None:
        t["climatizadora"] = np.where(X["ahu_on_cmd"].to_numpy() == 1, "en marcha", "parada")
        t["horario"] = np.where(X["comfort_now"].to_numpy() == 1, "confort", "resto")
    t["segmento"] = meta["segmento"].to_numpy() if "segmento" in meta else segmento(meta).to_numpy()
    filas = []
    for corte in [c for c in t.columns if c not in ("error", "referencia")]:
        g = t.groupby(corte, observed=True)
        filas.append(pd.DataFrame({"corte": corte, "valor": g.size().index.astype(str), "n": g.size().to_numpy(),
                                   "mae": g["error"].mean().to_numpy(),
                                   "mae_nada_cambia": g["referencia"].mean().to_numpy()}))
    r = pd.concat(filas, ignore_index=True)
    return r.assign(parte_del_error=r["mae"] * r["n"] / t["error"].sum())


# ----------------------------------------------------------------------------- sello

def sellar(rutas_modelos, ruta_sello: Path) -> dict:
    """Garantiza que los modelos no cambian después de abrir el test.

    La primera vez guarda la huella de cada modelo. Las siguientes comprueba que coinciden.
    """
    huellas = {Path(r).name: sha256(Path(r)) for r in rutas_modelos}
    ruta_sello = Path(ruta_sello)
    if ruta_sello.exists():
        sello = json.loads(ruta_sello.read_text(encoding="utf-8"))
        if sello["modelos"] != huellas:
            raise RuntimeError("Los modelos han cambiado después de abrir el test")
        return sello
    sello = {"fecha": dt.datetime.now().isoformat(timespec="seconds"),
             "sklearn": sklearn.__version__, "modelos": huellas}
    ruta_sello.parent.mkdir(parents=True, exist_ok=True)
    ruta_sello.write_text(json.dumps(sello, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return sello
