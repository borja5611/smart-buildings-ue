"""Celdas del notebook 08: modelos de predicción, ajuste y elección (P4)."""

CABECERA = r'''
import sys
from pathlib import Path

ROOT = next(p for p in [Path.cwd(), *Path.cwd().parents]
            if (p / "smart_buildings" / "evaluate.py").exists())
sys.path.insert(0, str(ROOT / "src"))

import json
import os
import re
import tempfile
import time
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from IPython.display import Markdown, display
from scipy.linalg import LinAlgWarning
from sklearn.base import clone
from sklearn.exceptions import ConvergenceWarning

from sbue import modelos as M, viz
from sbue.features import FISICAS, META
from sbue.paths import DATA_SAMPLE, METRICS

SEED = 42
np.random.seed(SEED)
viz.estilo()
plt.rcParams.update({"savefig.dpi": 200, "font.size": 9, "axes.titlesize": 9.5, "legend.fontsize": 8})
pd.options.display.float_format = "{:.4f}".format
for aviso in (DeprecationWarning, ConvergenceWarning, LinAlgWarning):
    warnings.filterwarnings("ignore", category=aviso)
%matplotlib inline

# Con SBUE_RAPIDO=1 se hace una prueba corta, con menos datos, que no guarda nada en el repositorio.
RAPIDO = os.environ.get("SBUE_RAPIDO", "0") == "1"
TEMPORAL = Path(tempfile.mkdtemp(prefix="sbue_rapido_")) if RAPIDO else None
CM = 1 / 2.54  # las figuras se dibujan al tamaño que tienen en el informe
TAREA = {"regresion": "regresión", "clasificacion": "clasificación"}
T0 = time.perf_counter()

NOMBRES = {"nada cambia": "Nada cambia (referencia)", "siempre sí": "Siempre sí (referencia)",
           "persistencia": "Persistencia (referencia)", "lineal": "Lineal", "arbol": "Árbol de decisión",
           "bosque": "Bosque aleatorio", "hgb": "Gradient boosting", "hgb_ajustado": "Gradient boosting ajustado",
           "mlp": "Red neuronal"}
CORTO = NOMBRES | {"arbol": "Árbol", "bosque": "Bosque", "hgb": "GB", "hgb_ajustado": "GB ajustado"}


def escribir(tabla, nombre):
    """Guarda una tabla o un diccionario en results/metrics/. En modo rápido, en una carpeta temporal."""
    destino = (TEMPORAL or METRICS) / nombre
    if destino.suffix == ".json":
        destino.write_text(json.dumps(tabla, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    elif destino.suffix == ".parquet":
        tabla.to_parquet(destino, index=False)
    else:
        tabla.to_csv(destino, index=False, float_format="%.6g", lineterminator="\n")


def guardar(fig, nombre):
    """Guarda la figura en results/figures/. En modo rápido solo la enseña."""
    if RAPIDO:
        plt.show()
    else:
        viz.guardar(fig, nombre)


def reloj(texto):
    linea = f"[{(time.perf_counter() - T0) / 60:5.1f} min] {texto}"
    print(linea)
    if os.environ.get("SBUE_LOG"):
        with open(os.environ["SBUE_LOG"], "a", encoding="utf-8") as f:
            f.write(linea + "\n")


print(f"Modo {'rápido (prueba)' if RAPIDO else 'completo'} · {M.NJOBS} hilos")
'''

CELDAS = [
("md", r'''
# 08 · Modelos de predicción: comparación, ajuste y elección

**Objetivo.** Entrenar y comparar modelos que predicen qué le va a pasar a cada zona, ajustar sus hiperparámetros y elegir uno por objetivo.

- **Rol de la guía:** P4 (modelos y optimización)
- **Apartado de la rúbrica:** d (selección y entrenamiento de modelos) y e (optimización)
- **Lee:** `p4_trainval.parquet` y `p4_edificios_nuevos.parquet`, en `data/sample/`, y las dos muestras grandes de `data/ampliado/`
- **Escribe:** `results/metrics/08_*`, `results/figures/08_modelos_*.png` y `models/p4_*.joblib`

Este notebook no simula. Entero tarda cerca de una hora. Con la variable de entorno `SBUE_RAPIDO=1` hace una prueba de pocos minutos que no guarda nada.
'''),
("code", CABECERA),
("md", r'''
## 1. Qué se predice y cómo se valida

| Objetivo | Tipo | Pregunta | Para qué sirve |
|---|---|---|---|
| `dT_next` | Regresión | ¿Cuántos grados cambia la zona en los próximos 5 minutos? | Es el modelo térmico: permite probar una acción antes de aplicarla |
| `out_of_band_next_1h` | Clasificación | ¿Saldrá de su banda en la próxima hora? | Alarma temprana |

**Se valida dejando fuera un edificio entero cada vez.** El uso real es un edificio que el modelo no conoce. Si se partieran las filas al azar, el
modelo vería en entrenamiento filas casi idénticas a las de validación (la misma zona, cinco minutos antes) y el resultado saldría falsamente bueno.

**Momento de predecir.** Al principio de cada paso de cinco minutos, con las órdenes de ese paso ya decididas y antes de aplicarlas. Así lo usa un
controlador: prueba una orden candidata con el modelo antes de enviarla. Por eso solo entran variables que se conocen en ese momento. Dos que se medían
durante el paso (la temperatura del aire que sale de la climatizadora y su diferencia con la zona) se quitaron (decisión D68); la sección 7 d) mide qué
pasa con ellas y sin las órdenes del paso.

**Los datos de la evaluación final no se abren en este notebook.** Lo comprueba un test automático (`tests/test_planb_datos.py`).

## 2. Datos
'''),
("code", r'''
df = M.cargar("p4_trainval", rapido=RAPIDO)
X, y_reg, y_cls, grupos, meta, cls_ok = M.preparar(df)
Xc, yc, gc = X[cls_ok], y_cls[cls_ok].astype(int), grupos[cls_ok]     # para clasificar, sin la última hora de cada episodio
DATOS = {"regresion": (X, y_reg, grupos), "clasificacion": (Xc, yc, gc)}

assert not set(X.columns) & set(META), "Hay identificadores entre las variables"
print(f"{len(X):,} filas · {X.shape[1]} variables · {grupos.nunique()} edificios · {meta['episode_id'].nunique()} episodios")
pd.DataFrame({"filas": grupos.value_counts().sort_index(),
              "cambio medio en 5 min (°C)": y_reg.abs().groupby(grupos).mean(),
              "sale de la banda en 1 h (%)": 100 * yc.groupby(gc).mean()}).round(2)
'''),
("code", r'''
TIPOS = {
    "Aire enviado en los pasos anteriores": FISICAS,
    "Temperatura de la zona y su banda": ["zone_temp_c", "zone_temp_lag1_c", "zone_temp_lag3_c", "dT_prev",
                                          "band_low_c", "band_high_c", "dist_to_band_c"],
    "Exterior": ["outside_temp_c", "delta_out_c"],
    "Compuerta y recalentamiento de la zona": ["damper_cmd_frac", "reheat_cmd_frac", "damper_obs_frac", "reheat_obs_frac"],
    "Climatizadora y agua caliente": ["ahu_on_cmd", "ahu_sat_cmd_c", "ahu_pressure_cmd_frac", "ahu_recirc_cmd_frac",
                                      "ahu_zone_count", "hw_pump_cmd", "hw_temp_cmd_c"],
    "Hora, calendario y ocupación": ["hour_sin", "hour_cos", "dow_sin", "dow_cos", "is_weekday", "comfort_now",
                                     "comfort_soon", "occupants"],
}
assert sorted(sum(TIPOS.values(), [])) == sorted(X.columns)
assert not set(M.POSTERIORES) & set(X.columns), "Hay variables que no se conocen al predecir"
pd.DataFrame([(t, len(c), ", ".join(c)) for t, c in TIPOS.items()], columns=["grupo", "nº", "variables"]).style.hide(axis="index")
'''),
("md", r'''
Las variables describen la zona, lo que se le ha ordenado y el momento. **Ninguna dice qué edificio, qué ciudad o qué política es:** un modelo que
memorizara eso no serviría en un edificio nuevo. Todas se conocen en el momento de predecir.

El objetivo de clasificación está bastante equilibrado: algo más de la mitad de las filas acaban fuera de la banda. No hace falta remuestrear.

## 3. Referencias sencillas

Antes de entrenar nada, se mide qué se consigue sin modelo. Todo lo demás se compara con esto.

- **Regresión, «nada cambia»:** la temperatura dentro de 5 minutos será la de ahora.
- **Clasificación, «siempre sí»:** todas las zonas saldrán de la banda.
- **Clasificación, «persistencia»:** saldrá de la banda la que ya está fuera.
'''),
("code", r'''
res = {"regresion": [], "clasificacion": []}    # una fila por modelo
detalle = []                                     # una fila por modelo y edificio dejado fuera
oof = {}                                         # predicción de cada fila hecha sin ver su edificio


def anotar(tarea, resumen, por_edificio):
    res[tarea].append(resumen)
    detalle.extend({"tarea": tarea} | f for f in por_edificio)


def tabla(tarea):
    """Validación por edificio: media, desviación entre edificios y valor en entrenamiento."""
    t = pd.DataFrame(res[tarea]).set_index("modelo")
    columnas = (["mae", "mae_desv", "mae_train", "rmse", "r2", "ajuste_s"] if tarea == "regresion" else
                ["accuracy", "precision", "recall", "f1", "f1_desv", "f1_train", "roc_auc", "roc_auc_desv", "roc_auc_train", "ap", "ajuste_s"])
    return t[[c for c in columnas if c in t]].rename(index=NOMBRES)


anotar("regresion", *M.medir_referencia("nada cambia", M.referencia_regresion(y_reg), y_reg, grupos, "regresion"))
anotar("clasificacion", *M.medir_referencia("siempre sí", np.ones(len(yc)), yc, gc, "clasificacion"))
anotar("clasificacion", *M.medir_referencia("persistencia", M.referencia_clasificacion(Xc), yc, gc, "clasificacion"))
display(tabla("regresion"), tabla("clasificacion"))
'''),
("md", r'''
La persistencia es una referencia exigente: la mayoría de las zonas que están fuera de la banda siguen fuera una hora después. Un clasificador solo
aporta algo si la supera.

## 4. Cinco modelos por objetivo

Se prueban cinco tipos de modelo, de más sencillo a menos, todos vistos en la asignatura. Sus hiperparámetros se fijaron antes de ver ningún resultado.
'''),
("code", r'''
justificacion = pd.DataFrame([
    ("lineal", "Ridge (regresión) y regresión logística (clasificación)",
     "Si la física es casi lineal, basta, y se entiende coeficiente a coeficiente",
     "No recoge umbrales ni efectos combinados: la compuerta solo importa si la climatizadora está en marcha"),
    ("arbol", "Árbol de decisión",
     "Aprende reglas con umbrales, como las de un controlador, y se puede leer",
     "Predice a escalones y es inestable: cambia mucho si cambian un poco los datos"),
    ("bosque", "Bosque aleatorio (bagging)",
     "Promedia muchos árboles y corrige esa inestabilidad",
     "Ocupa mucho y tiende a memorizar el entrenamiento"),
    ("hgb", "Gradient boosting por histogramas",
     "Cada árbol corrige el error de los anteriores; suele ser el más preciso con datos en tabla",
     "Tiene más hiperparámetros y sobreajusta si no se detiene a tiempo"),
    ("mlp", "Red neuronal (perceptrón multicapa, 64 y 32 neuronas)",
     "Aproxima relaciones suaves y no lineales entre variables continuas",
     "Necesita escalado y es la más difícil de interpretar"),
], columns=["modelo", "tecnica", "por_que_puede_encajar", "desventaja"])
escribir(justificacion, "08_modelos_justificacion.csv")
justificacion.assign(modelo=justificacion["modelo"].map(NOMBRES)).style.hide(axis="index")
'''),
("md", r'''
Los cinco se miden **en igualdad de condiciones**: mismos pliegues (un edificio fuera cada vez), mismas variables y mismas métricas. El modelo lineal y la red
llevan el escalado dentro de su `Pipeline`, así que cada pliegue aprende su propia escala solo con sus datos de entrenamiento.
'''),
("code", r'''
CATALOGO = {"regresion": M.catalogo_regresion(X.columns), "clasificacion": M.catalogo_clasificacion(X.columns)}
for tarea, (Xa, ya, ga) in DATOS.items():
    for nombre, modelo in CATALOGO[tarea].items():
        resumen, por_edificio, oof[tarea, nombre] = M.medir(nombre, modelo, Xa, ya, ga, tarea)
        anotar(tarea, resumen, por_edificio)
        reloj(f"{tarea}: {nombre}")
display(tabla("regresion"), tabla("clasificacion"))
'''),
("code", r'''
t = pd.DataFrame(res["regresion"]).set_index("modelo")
ref, m = t.loc["nada cambia", "mae"], t.drop(index="nada cambia")["mae"].sort_values()
c = pd.DataFrame(res["clasificacion"]).set_index("modelo")
pers, mc = c.loc["persistencia"], c.drop(index=["siempre sí", "persistencia"]).sort_values("roc_auc", ascending=False)
peores = [NOMBRES[i].lower() for i in mc.index if mc.loc[i, "f1"] < pers["f1"]]
display(Markdown(
    f"**Regresión.** Suponer que nada cambia falla {ref:.2f} °C de media. Todos los modelos lo mejoran: el mejor, "
    f"{NOMBRES[m.index[0]].lower()}, se queda en {m.iloc[0]:.3f} °C, {ref / m.iloc[0]:.0f} veces menos; el peor, "
    f"{NOMBRES[m.index[-1]].lower()}, en {m.iloc[-1]:.3f} °C.\n\n"
    f"**Clasificación.** La persistencia tiene un F1 de {pers['f1']:.3f}. El mejor modelo, {NOMBRES[mc.index[0]].lower()}, "
    f"llega a {mc['f1'].iloc[0]:.3f}, con un área ROC de {mc['roc_auc'].iloc[0]:.3f}. "
    + (f"**No superan a la persistencia:** {', '.join(peores)}. La relación no es lineal: que una zona se salga depende de umbrales "
       f"(la banda, la climatizadora en marcha o parada), y un modelo lineal no los representa." if peores else
       "Todos superan a la persistencia.")))
'''),
("md", r'''
## 5. Optimización de hiperparámetros

Se ajustan dos modelos, uno con cada método de búsqueda:

- **Modelo lineal, búsqueda en rejilla.** Solo tiene un hiperparámetro, la regularización, así que se prueban todos los valores.
- **Gradient boosting, búsqueda aleatoria.** Tiene cinco, y probar las 512 combinaciones sería lento: se prueban 30 al azar (20 en clasificación).

Las dos validan por edificio, igual que el resto del notebook. La rejilla del gradient boosting se fijó antes de empezar:

| Hiperparámetro | Valores | Qué controla |
|---|---|---|
| `learning_rate` | 0,03 · 0,05 · 0,1 · 0,2 | Cuánto corrige cada árbol. Más bajo, más lento y más fino |
| `max_leaf_nodes` | 31 · 63 · 127 · 255 | Complejidad de cada árbol |
| `min_samples_leaf` | 20 · 50 · 100 · 200 | Filas mínimas por hoja. Más alto, menos sobreajuste |
| `l2_regularization` | 0 · 0,1 · 1 · 10 | Penaliza las hojas con valores extremos |
| `max_iter` | 300 · 600 | Máximo de árboles |

Además se usa **parada temprana**: el entrenamiento aparta un 10 % de sus filas y se detiene si el error en ellas lleva 20 árboles sin mejorar.
'''),
("code", r'''
b_lineal = {tarea: M.buscar_lineal(Xa, ya, ga, tarea) for tarea, (Xa, ya, ga) in DATOS.items()}
for tarea, b in b_lineal.items():
    escribir(M.tabla_busqueda(b, 99), f"08_hpo_lineal_{tarea}.csv")
    display(Markdown(f"**Lineal, {TAREA[tarea]}** (validación: {'MAE' if tarea == 'regresion' else 'área ROC'})"), M.tabla_busqueda(b, 5))
reloj("búsqueda en rejilla del lineal")
'''),
("code", r'''
N_ITER = {"regresion": 30, "clasificacion": 20}
b_hgb = {}
for tarea, (Xa, ya, ga) in DATOS.items():
    b_hgb[tarea] = M.buscar_hgb(Xa, ya, ga, tarea, n_iter=N_ITER[tarea], rapido=RAPIDO)
    escribir(M.tabla_busqueda(b_hgb[tarea], 999), f"08_hpo_{tarea}.csv")
    reloj(f"búsqueda aleatoria del gradient boosting, {tarea}")
    display(Markdown(f"**Gradient boosting, {TAREA[tarea]}:** los 10 mejores de {len(b_hgb[tarea].cv_results_['params'])} intentos"),
            M.tabla_busqueda(b_hgb[tarea]))
'''),
("code", r'''
MEJOR = {tarea: dict(b.best_params_) for tarea, b in b_hgb.items()}
AJUSTADO = {tarea: M.hgb(tarea, **M.PARADA_HGB, **MEJOR[tarea]) for tarea in MEJOR}

lineas = []
for tarea, mejores in MEJOR.items():
    borde = [f"`{p}` = {v}" for p, v in mejores.items() if v in (min(M.REJILLA_HGB[p]), max(M.REJILLA_HGB[p]))]
    lineas.append(f"- **{TAREA[tarea].capitalize()}:** " + ", ".join(f"`{p}` = {v}" for p, v in mejores.items()) + ". "
                  + (f"En el borde de la rejilla: {', '.join(borde)}." if borde else "Ningún valor cae en el borde de la rejilla."))
display(Markdown("**Hiperparámetros elegidos**\n\n" + "\n".join(lineas)))
'''),
("md", r'''
Un valor en el borde de la rejilla indica que el óptimo podría estar más allá. Solo importa si el error sigue bajando en esa dirección, y eso lo dice la
curva de validación de la sección 6.

El gradient boosting ajustado se mide ahora igual que los demás y se añade a las tablas como «ajustado».
'''),
("code", r'''
for tarea, (Xa, ya, ga) in DATOS.items():
    resumen, por_edificio, oof[tarea, "hgb_ajustado"] = M.medir("hgb_ajustado", AJUSTADO[tarea], Xa, ya, ga, tarea)
    anotar(tarea, resumen, por_edificio)
reloj("gradient boosting ajustado")

escribir(pd.DataFrame(res["regresion"]), "08_cv_regresion.csv")
escribir(pd.DataFrame(res["clasificacion"]), "08_cv_clasificacion.csv")
escribir(pd.DataFrame(detalle), "08_cv_por_edificio.csv")
# Predicciones fuera de pliegue: las usan el umbral (sección 9) y el notebook 09.
escribir(meta[["building", "vav_id", "episode_id", "step"]].assign(
    y_reg=y_reg, pred_reg=oof["regresion", "hgb_ajustado"], y_cls=y_cls, prob_cls=oof["clasificacion", "hgb_ajustado"]),
    "08_oof.parquet")
display(tabla("regresion"), tabla("clasificacion"))
'''),
("code", r'''
fig, (a, b) = plt.subplots(1, 2, figsize=(16 * CM, 7.2 * CM), constrained_layout=True)
t = pd.DataFrame(res["regresion"]).set_index("modelo")
m = t.drop(index="nada cambia").sort_values("mae")
a.barh([CORTO[i] for i in m.index], m["mae"], xerr=m["mae_desv"], color=viz.AZUL, edgecolor=viz.TINTA, hatch="///",
       linewidth=0.6, error_kw={"elinewidth": 1, "capsize": 2})
a.axvline(t.loc["nada cambia", "mae"], color=viz.TINTA, linestyle="--", linewidth=1.2, label="Referencia: nada cambia")
a.set(xscale="log", xlabel="MAE en validación (°C), escala logarítmica", title="Regresión: cambio de temperatura")
a.set_xticks([0.05, 0.1, 0.2, 0.5], ["0.05", "0.1", "0.2", "0.5"])
a.minorticks_off()
a.invert_yaxis()
a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), frameon=False, fontsize=7.5)

c = pd.DataFrame(res["clasificacion"]).set_index("modelo")
mc = c.drop(index=["siempre sí", "persistencia"]).sort_values("roc_auc", ascending=False)
pos = np.arange(len(mc))
b.barh(pos - 0.2, mc["f1"], 0.4, xerr=mc["f1_desv"], color=viz.AZUL, edgecolor=viz.TINTA, hatch="///", linewidth=0.6,
       label="F1", error_kw={"elinewidth": 1, "capsize": 2})
b.barh(pos + 0.2, mc["roc_auc"], 0.4, xerr=mc["roc_auc_desv"], color=viz.NARANJA, edgecolor=viz.TINTA, hatch="..", linewidth=0.6,
       label="Área ROC", error_kw={"elinewidth": 1, "capsize": 2})
b.axvline(c.loc["persistencia", "f1"], color=viz.TINTA, linestyle="--", linewidth=1.2, label="F1 de la persistencia")
b.set(yticks=pos, yticklabels=[CORTO[i] for i in mc.index], xlim=(0.7, 1.005), xlabel="Validación (más alto es mejor)",
      title="Clasificación: ¿saldrá de la banda?")
b.invert_yaxis()
b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncols=3, frameon=False, fontsize=7.5, columnspacing=1, handlelength=1.6)
guardar(fig, "08_modelos_comparacion")
'''),
("code", r'''
porc = lambda antes, ahora: 100 * (1 - ahora / antes)
r, c = pd.DataFrame(res["regresion"]).set_index("modelo"), pd.DataFrame(res["clasificacion"]).set_index("modelo")
display(Markdown(
    f"**Qué aporta el ajuste.** En regresión, el MAE del gradient boosting pasa de {r.loc['hgb', 'mae']:.4f} a "
    f"{r.loc['hgb_ajustado', 'mae']:.4f} °C ({porc(r.loc['hgb', 'mae'], r.loc['hgb_ajustado', 'mae']):.0f} % menos). En clasificación, el área ROC "
    f"pasa de {c.loc['hgb', 'roc_auc']:.4f} a {c.loc['hgb_ajustado', 'roc_auc']:.4f}: ahí ya quedaba poco margen. "
    f"El modelo lineal apenas cambia con la regularización: su límite no es el ajuste, sino que la relación no es lineal."))
'''),
("md", r'''
## 6. Sobreajuste

Un modelo sobreajusta cuando acierta mucho más en los datos con los que se entrenó que en los nuevos. Se mira de tres formas.

**a) Entrenamiento frente a validación.** Un cociente cercano a 1 indica que el modelo se comporta igual con datos nuevos.
'''),
("code", r'''
r = pd.DataFrame(res["regresion"]).dropna(subset=["mae_train"]).set_index("modelo")
c = pd.DataFrame(res["clasificacion"]).dropna(subset=["roc_auc_train"]).set_index("modelo")
sobreajuste = pd.DataFrame({
    "MAE entrenamiento": r["mae_train"], "MAE validación": r["mae"], "validación / entrenamiento": r["mae"] / r["mae_train"],
    "error ROC entrenamiento": 1 - c["roc_auc_train"], "error ROC validación": 1 - c["roc_auc"],
    "validación / entrenamiento (ROC)": (1 - c["roc_auc"]) / (1 - c["roc_auc_train"])})
escribir(sobreajuste.reset_index(), "08_sobreajuste.csv")
display(sobreajuste.rename(index=NOMBRES))
peor = sobreajuste["validación / entrenamiento"].idxmax()
display(Markdown(
    f"El que más distancia tiene entre entrenamiento y validación es **{NOMBRES[peor].lower()}**: falla "
    f"{sobreajuste.loc[peor, 'validación / entrenamiento']:.1f} veces más en un edificio nuevo que en los suyos. Memoriza parte del entrenamiento. "
    f"Eso no lo invalida, porque lo que cuenta es el error en validación, pero avisa de que su ventaja se puede reducir fuera de estos datos. "
    f"El modelo lineal casi no tiene distancia ({sobreajuste.loc['lineal', 'validación / entrenamiento']:.2f}): no sobreajusta, pero tampoco llega."))
'''),
("md", r'''
**b) Curva de validación.** Se cambia solo la complejidad de los árboles del gradient boosting ajustado y se mira dónde deja de mejorar la validación.
'''),
("code", r'''
VALORES = (7, 31, 127) if RAPIDO else (7, 15, 31, 63, 127, 255)
curva = M.curva_validacion_hgb(X, y_reg, grupos, MEJOR["regresion"], valores=VALORES)
escribir(curva, "08_curva_validacion.csv")
reloj("curva de validación")
curva[["max_leaf_nodes", "mae_train", "mae", "mae_desv"]]
'''),
("md", r'''
**c) Validación cruzada anidada.** La búsqueda de hiperparámetros elige mirando la validación, así que su mejor resultado puede ser optimista. Para medirlo, se
repite la búsqueda dentro de cada pliegue: el edificio que queda fuera no interviene ni en el entrenamiento ni en la elección de hiperparámetros. Su
error se compara con el que dan, en esos mismos pliegues y con los mismos datos, los hiperparámetros elegidos en la sección 5.

**Alcance, dicho con precisión.** Se hace en los dos objetivos, pero es una versión reducida de la búsqueda de la sección 5: 8 combinaciones por búsqueda
interior (en lugar de 30 y 20) y, si la estimación de tiempo pasa de 12 minutos, la mitad de los episodios de cada edificio. Mide si elegir mirando la
validación infla el resultado; no repite la búsqueda completa.
'''),
("code", r'''
if RAPIDO:
    anidada = None
    print("Omitido en modo rápido")
else:
    n_edif = grupos.nunique()
    minutos = pd.Series(b_hgb["regresion"].cv_results_["mean_fit_time"]).mean() * n_edif * (8 * (n_edif - 1) + 1) / 60
    MITAD = minutos > 12     # si se alarga, se usa la mitad de los episodios de cada edificio
    anidada = M.cv_anidada_hgb(X, y_reg, grupos, "regresion", n_iter=8, meta=meta, mitad=MITAD, referencia=MEJOR["regresion"])
    escribir(anidada, "08_cv_anidada.csv")
    reloj(f"validación anidada (estimación previa: {minutos:.0f} min; mitad de episodios: {MITAD})")
    display(anidada[["edificio", "n", "mae_exterior", "mae_referencia", "mae_interior"]])
    anidada_cls = M.cv_anidada_hgb(Xc, yc, gc, "clasificacion", n_iter=8, meta=meta[cls_ok], mitad=MITAD, referencia=MEJOR["clasificacion"])
    escribir(anidada_cls, "08_cv_anidada_clasificacion.csv")
    reloj("validación anidada, clasificación")
    display(anidada_cls[["edificio", "n", "roc_auc_exterior", "roc_auc_referencia", "roc_auc_interior"]])
    fuera, fijo, busqueda = anidada["mae_exterior"].mean(), anidada["mae_referencia"].mean(), -b_hgb["regresion"].best_score_
    distintas = anidada["parametros"].nunique()
    display(Markdown(
        f"El error en los edificios que no intervinieron en nada es de **{fuera:.4f} °C**. Con los hiperparámetros de la sección 5 fijos, en los mismos "
        f"pliegues y con los mismos datos, es de {fijo:.4f} °C ({100 * (fuera / fijo - 1):+.1f} %). "
        + ("La diferencia es pequeña: elegir los hiperparámetros mirando la validación no ha inflado el resultado." if fuera / fijo < 1.05 else
           "La búsqueda era optimista: la cifra honesta es la exterior.")
        + (f" En los {len(anidada)} pliegues la búsqueda interior elige la misma combinación." if distintas == 1 else
           f" La búsqueda interior elige {distintas} combinaciones distintas en {len(anidada)} pliegues.")
        + (f" Para acortar se usó la mitad de los episodios de cada edificio; con todos, la sección 5 da {busqueda:.4f} °C." if MITAD else
           f" La búsqueda de la sección 5 da {busqueda:.4f} °C.")
        + f"\n\n**Clasificación.** Área ROC en los edificios que no intervinieron: **{anidada_cls['roc_auc_exterior'].mean():.4f}**, frente a "
          f"{anidada_cls['roc_auc_referencia'].mean():.4f} con los hiperparámetros de la sección 5 en los mismos pliegues "
          f"(error 1 − área: {100 * ((1 - anidada_cls['roc_auc_exterior'].mean()) / (1 - anidada_cls['roc_auc_referencia'].mean()) - 1):+.1f} %)."))
'''),
("code", r'''
fig, (a, b) = plt.subplots(1, 2, figsize=(16 * CM, 7 * CM), constrained_layout=True)
a.plot(curva["max_leaf_nodes"], curva["mae_train"], marker="s", color=viz.GRIS, linestyle="--", label="Entrenamiento")
a.errorbar(curva["max_leaf_nodes"], curva["mae"], yerr=curva["mae_desv"], marker="o", color=viz.AZUL, capsize=2, label="Validación (± desviación)")
a.axvline(MEJOR["regresion"]["max_leaf_nodes"], color=viz.TINTA, linestyle=":", linewidth=1)
a.set(xscale="log", xticks=list(curva["max_leaf_nodes"]), xticklabels=list(curva["max_leaf_nodes"]),
      xlabel="Hojas por árbol (max_leaf_nodes)", ylabel="MAE (°C)", title="Gradient boosting: complejidad")
a.minorticks_off()
a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncols=2, frameon=False, fontsize=7.5, columnspacing=1)

s = sobreajuste.sort_values("MAE validación")
pos = np.arange(len(s))
b.barh(pos - 0.2, s["MAE entrenamiento"], 0.4, color=viz.GRIS, edgecolor=viz.TINTA, hatch="xx", linewidth=0.6, label="Entrenamiento")
b.barh(pos + 0.2, s["MAE validación"], 0.4, color=viz.AZUL, edgecolor=viz.TINTA, hatch="///", linewidth=0.6, label="Validación")
b.set(yticks=pos, yticklabels=[CORTO[i] for i in s.index], xlabel="MAE (°C)", title="Entrenamiento frente a validación")
b.invert_yaxis()
b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncols=2, frameon=False, fontsize=7.5, columnspacing=1)
guardar(fig, "08_modelos_sobreajuste")
'''),
("code", r'''
mejor_hojas = curva.loc[curva["mae"].idxmin()]
ultimo, penultimo = curva.iloc[-1], curva.iloc[-2]
display(Markdown(
    f"**Lectura.** El error de validación baja al dar más hojas a los árboles y se estabiliza: de {int(penultimo['max_leaf_nodes'])} a "
    f"{int(ultimo['max_leaf_nodes'])} hojas cambia un {100 * (ultimo['mae'] / penultimo['mae'] - 1):+.1f} %, menos que la desviación entre edificios "
    f"({ultimo['mae_desv']:.4f} °C). El de entrenamiento sigue bajando. Dar más complejidad ya no aporta y aumentaría el sobreajuste, "
    f"así que no hace falta ampliar la rejilla aunque el valor elegido ({MEJOR['regresion']['max_leaf_nodes']}) esté cerca de su borde."))
'''),
("md", r'''
## 7. Tres experimentos propios

### a) ¿Importa el retardo del sensor?

El análisis exploratorio (notebook 04) descubrió que el sensor de cada zona va un paso por detrás: lo que cambia ahora se debe al aire enviado hace cinco
minutos. Cuatro variables salieron de ese análisis: tres resumen el aire enviado en los dos pasos anteriores y la cuarta es la superficie de la zona,
que escala su efecto. Se mide el mismo modelo sin las tres del aire (el retardo propiamente dicho) y sin las cuatro.
'''),
("code", r'''
X_sin = X.drop(columns=FISICAS)
AIRE = [c for c in FISICAS if c != "superficie_m2"]
X_sin_aire = X.drop(columns=AIRE)
filas = []
for nombre in ("lineal", "hgb_ajustado"):
    modelo = (lambda cols: M.catalogo_regresion(cols)["lineal"]) if nombre == "lineal" else (lambda cols: AJUSTADO["regresion"])
    sin, _, _ = M.medir(nombre, modelo(X_sin.columns), X_sin, y_reg, grupos, "regresion")
    sin_aire, _, _ = M.medir(nombre, modelo(X_sin_aire.columns), X_sin_aire, y_reg, grupos, "regresion")
    con = next(f for f in res["regresion"] if f["modelo"] == nombre)
    filas.append({"modelo": nombre, "mae_con": con["mae"], "mae_con_desv": con["mae_desv"], "mae_sin": sin["mae"],
                  "mae_sin_desv": sin["mae_desv"], "veces_peor_sin": sin["mae"] / con["mae"],
                  "mae_sin_aire": sin_aire["mae"], "mae_sin_aire_desv": sin_aire["mae_desv"], "veces_peor_sin_aire": sin_aire["mae"] / con["mae"]})
retardo = pd.DataFrame(filas)
escribir(retardo, "08_retardo.csv")
reloj("experimento del retardo")

fig, a = plt.subplots(figsize=(9 * CM, 6.5 * CM), constrained_layout=True)
pos = np.arange(len(retardo))
a.bar(pos - 0.27, retardo["mae_sin"], 0.27, yerr=retardo["mae_sin_desv"], color=viz.GRIS, edgecolor=viz.TINTA, hatch="xx", linewidth=0.6,
      capsize=2, label="Sin las cuatro")
a.bar(pos, retardo["mae_sin_aire"], 0.27, yerr=retardo["mae_sin_aire_desv"], color=viz.NARANJA, edgecolor=viz.TINTA, hatch="..", linewidth=0.6,
      capsize=2, label="Sin las tres del aire")
a.bar(pos + 0.27, retardo["mae_con"], 0.27, yerr=retardo["mae_con_desv"], color=viz.AZUL, edgecolor=viz.TINTA, hatch="///", linewidth=0.6,
      capsize=2, label="Con todas")
a.set(xticks=pos, xticklabels=[CORTO[n] for n in retardo["modelo"]], ylabel="MAE en validación (°C)", title="Efecto del retardo del sensor")
a.legend()
guardar(fig, "08_modelos_retardo")
display(retardo.assign(modelo=retardo["modelo"].map(NOMBRES)))
'''),
("code", r'''
l, g = retardo.set_index("modelo").loc["lineal"], retardo.set_index("modelo").loc["hgb_ajustado"]
display(Markdown(
    f"**Sí, y mucho.** Sin las cuatro variables el modelo lineal falla {l['veces_peor_sin']:.1f} veces más ({l['mae_sin']:.2f} frente a "
    f"{l['mae_con']:.2f} °C) y el gradient boosting, {g['veces_peor_sin']:.1f} veces más ({g['mae_sin']:.3f} frente a {g['mae_con']:.3f} °C). "
    f"Casi todo lo explica el retardo: quitando solo las tres del aire, manteniendo la superficie, el gradient boosting falla {g['veces_peor_sin_aire']:.1f} "
    f"veces más ({g['mae_sin_aire']:.3f} °C) y el lineal, {l['veces_peor_sin_aire']:.1f}. "
    f"Ningún modelo, por flexible que sea, recupera una información que no está en sus variables: el hallazgo del análisis vale más que cambiar de algoritmo."))
'''),
("md", r'''
### b) ¿Vale para edificios que no ha visto?

La validación por edificio ya responde, pero con solo cinco edificios. Aquí se entrena con los cinco del kit y se mide en seis edificios generados aparte, con
otros planos.
'''),
("code", r'''
df_nuevos = M.cargar("p4_edificios_nuevos", rapido=RAPIDO)
Xn, yn_reg, yn_cls, gn, meta_n, n_ok = M.preparar(df_nuevos)
ync = yn_cls[n_ok].astype(int)

SOLO_KIT = {"regresion": clone(AJUSTADO["regresion"]).fit(X, y_reg), "clasificacion": clone(AJUSTADO["clasificacion"]).fit(Xc, yc)}
lineal_kit = clone(CATALOGO["regresion"]["lineal"]).fit(X, y_reg)
filas = [{"tarea": "regresion", "modelo": n} | M.metricas("regresion", yn_reg, p) for n, p in (
             ("nada cambia", M.referencia_regresion(yn_reg)), ("lineal", lineal_kit.predict(Xn)),
             ("hgb_ajustado", SOLO_KIT["regresion"].predict(Xn)))]
filas += [{"tarea": "clasificacion", "modelo": n} | M.metricas("clasificacion", ync, p) for n, p in (
             ("siempre sí", np.ones(len(ync))), ("persistencia", M.referencia_clasificacion(Xn[n_ok])),
             ("hgb_ajustado", SOLO_KIT["clasificacion"].predict_proba(Xn[n_ok])[:, 1]))]
nuevos = pd.DataFrame(filas)
escribir(nuevos, "08_edificios_nuevos.csv")
reloj("edificios nuevos")
display(nuevos.assign(modelo=nuevos["modelo"].map(NOMBRES)).set_index(["tarea", "modelo"]).dropna(axis=1, how="all"))
'''),
("code", r'''
n = nuevos.set_index(["tarea", "modelo"])
a, b = n.loc[("regresion", "hgb_ajustado"), "mae"], n.loc[("regresion", "nada cambia"), "mae"]
v = pd.DataFrame(res["regresion"]).set_index("modelo")
display(Markdown(
    f"**Sí.** En los seis edificios nuevos el gradient boosting falla {a:.3f} °C, {b / a:.0f} veces menos que suponer que nada cambia ({b:.3f} °C). "
    f"En la validación con los edificios del kit la proporción era de {v.loc['nada cambia', 'mae'] / v.loc['hgb_ajustado', 'mae']:.0f} veces.\n\n"
    f"**Cuidado al comparar errores entre conjuntos:** en los edificios nuevos la temperatura cambia menos ({b:.2f} °C de media por paso, frente a "
    f"{v.loc['nada cambia', 'mae']:.2f}), porque su muestra no incluye las políticas más bruscas. Un error más bajo ahí no significa que el modelo sea "
    f"mejor. Lo que se puede comparar es la mejora sobre la referencia.\n\n"
    f"En clasificación, el área ROC en los edificios nuevos es {n.loc[('clasificacion', 'hgb_ajustado'), 'roc_auc']:.3f} y el F1, "
    f"{n.loc[('clasificacion', 'hgb_ajustado'), 'f1']:.3f} (persistencia: {n.loc[('clasificacion', 'persistencia'), 'f1']:.3f})."))
'''),
("md", r'''
### c) ¿Mejoraría con más datos?

Se entrena el gradient boosting ajustado con cada vez más filas de los cinco edificios del kit, hasta un millón, y se mide siempre en los seis edificios nuevos.
De aquí sale una decisión: **si con un millón el error baja al menos un 5 % respecto a 300.000, el modelo final se entrena con las muestras grandes.**
'''),
("code", r'''
if RAPIDO:
    aprendizaje, MEJORA_1M = None, 0.0
    print("Omitido en modo rápido")
else:
    aprendizaje = M.curva_aprendizaje(AJUSTADO["regresion"], M.cargar("p4_trainval_1M"), df_nuevos)
    escribir(aprendizaje, "08_curva_aprendizaje.csv")
    reloj("curva de aprendizaje")
    display(aprendizaje[["filas", "mae", "rmse", "r2", "ajuste_s"]])
    en = lambda filas: aprendizaje.loc[(aprendizaje["filas"] - filas).abs().idxmin(), "mae"]
    MEJORA_1M = 1 - en(1_000_000) / en(300_000)
    display(Markdown(
        f"De 300.000 a un millón de filas el error en edificios nuevos cambia un **{-100 * MEJORA_1M:+.1f} %** ({en(300_000):.4f} → {en(1_000_000):.4f} °C). "
        + ("Supera el 5 %: el modelo final se entrena con las muestras grandes." if MEJORA_1M >= 0.05 else
           "No llega al 5 %: más filas de los mismos edificios aportan poco, y el modelo final se entrena con las muestras normales. "
           "Lo que falta no son filas, sino variedad de edificios.")))
'''),
("md", r'''
### d) ¿Qué se sabe en el momento de predecir?

El modelo predice al principio del paso, con las órdenes ya decididas. Aquí se miden tres juegos de variables con el mismo gradient boosting ajustado y los
mismos pliegues:

- **Con las dos medidas durante el paso** (temperatura del aire que sale de la climatizadora y su diferencia con la zona). Es como se entrenó en una primera
  versión; se quitaron porque en el momento de predecir no se conocen (D68).
- **Las del modelo final.**
- **Sin las órdenes del paso.** Sirve para avisar antes de decidir qué hacer, por ejemplo como alarma independiente del controlador.
'''),
("code", r'''
X_post, _, _, _, _, _ = M.preparar(df, con_posteriores=True)
JUEGOS = {"con las dos medidas durante el paso": X_post, "modelo final": X, "sin las órdenes del paso": X.drop(columns=list(M.ORDENES))}
filas = []
for juego, Xj in JUEGOS.items():
    for tarea, (Xa, ya, ga) in (("regresion", (Xj, y_reg, grupos)), ("clasificacion", (Xj[cls_ok], yc, gc))):
        if juego == "modelo final":
            r = next(f for f in res[tarea] if f["modelo"] == "hgb_ajustado")
        else:
            r, _, _ = M.medir("hgb_ajustado", AJUSTADO[tarea], Xa, ya, ga, tarea)
        filas.append({"juego": juego, "variables": Xj.shape[1], "tarea": tarea}
                     | {k: r[k] for k in ("mae", "mae_desv", "f1", "roc_auc", "roc_auc_desv") if k in r})
disponibles = pd.DataFrame(filas)
escribir(disponibles, "08_variables_disponibles.csv")
reloj("experimento de las variables disponibles")
v = disponibles.pivot_table(index=["juego", "variables"], columns="tarea", values=["mae", "f1", "roc_auc"]).dropna(axis=1, how="all")
v = v.reindex(JUEGOS, level=0)
display(v)
r = disponibles[disponibles["tarea"] == "regresion"].set_index("juego")["mae"]
c = disponibles[disponibles["tarea"] == "clasificacion"].set_index("juego")["roc_auc"]
cambio = r["modelo final"] / r["con las dos medidas durante el paso"] - 1
sin_ordenes = r["sin las órdenes del paso"] / r["modelo final"] - 1
display(Markdown(
    f"Quitar las dos medidas durante el paso cambia el MAE de {r['con las dos medidas durante el paso']:.4f} a {r['modelo final']:.4f} °C "
    f"({100 * cambio:+.1f} %) y el área ROC de {c['con las dos medidas durante el paso']:.4f} a {c['modelo final']:.4f}. "
    + ("**El modelo no dependía de ellas.** " if abs(cambio) < 0.05 else "**Dependía de ellas:** parte de su acierto venía de información que no se tiene al predecir. ")
    + f"Sin las órdenes del paso, el MAE es {r['sin las órdenes del paso']:.4f} °C ({100 * sin_ordenes:+.1f} %) y el área ROC, {c['sin las órdenes del paso']:.4f}. "
    + ("Se puede avisar igual de bien antes de decidir la orden: en cinco minutos manda el aire enviado en los pasos anteriores, no la orden nueva, "
       "que el sensor todavía no nota." if abs(sin_ordenes) < 0.05 else
       "Las órdenes del paso sí aportan: para avisar antes de decidir, el modelo pierde precisión.")))
'''),
("md", r'''
## 8. Qué variables pesan más

Se mide con **importancia por permutación**: se desordena una variable y se mira cuánto empeora el error. Se hace en un edificio que el modelo no ha visto
(`building_train_8`), para medir lo que de verdad sirve al generalizar y no lo que el modelo ha memorizado.
'''),
("code", r'''
visto = (grupos != "building_train_8").to_numpy()
modelo_imp = clone(AJUSTADO["regresion"]).fit(X[visto], y_reg[visto])
imp = M.importancia(modelo_imp, X[~visto], y_reg[~visto], n=10_000 if RAPIDO else 50_000)
escribir(imp, "08_importancia.csv")
reloj("importancia por permutación")

top = imp.head(10).iloc[::-1]
fig, a = plt.subplots(figsize=(14 * CM, 7 * CM), constrained_layout=True)
a.barh(top["descripcion"], top["importancia"], xerr=top["desviacion"], color=viz.AZUL, edgecolor=viz.TINTA, hatch="///", linewidth=0.6,
       error_kw={"elinewidth": 1, "capsize": 2})
a.set(xlabel="Aumento del MAE al desordenar la variable (°C)", title="Las 10 variables que más pesan")
guardar(fig, "08_modelos_importancia")
imp.head(10)
'''),
("code", r'''
esperadas = {"aire_prev_c", "aire_prev2_c", "dT_prev"}
primeras = list(imp["variable"].head(5))
parte = imp["importancia"].head(3).sum() / imp["importancia"].clip(lower=0).sum()
display(Markdown(
    "Las tres primeras son "
    + "; ".join(f"{M.DESCRIPCION[v].lower()} (`{v}`)" for v in primeras[:3])
    + f". Reúnen el {100 * parte:.0f} % de la suma de importancias. "
    + ("**Tiene sentido físico:** mandan el aire enviado en los pasos anteriores y la inercia de la zona, que es justo lo que el retardo del sensor hacía esperar."
       if esperadas <= set(primeras) else
       f"De las tres que la física hacía esperar (`aire_prev_c`, `aire_prev2_c` y `dT_prev`), están entre las cinco primeras: "
       f"{', '.join(sorted(esperadas & set(primeras))) or 'ninguna'}.")
    + " Las variables de calendario y ocupación apenas cuentan para un horizonte de cinco minutos."))
'''),
("md", r'''
## 9. Elección y guardado

**La regla se escribió antes de aplicarla:**

1. Gana el modelo con mejor media en la validación por edificio.
2. Pero si otro **más sencillo** queda a menos de una desviación entre edificios, o a menos del 5 %, se elige el más sencillo. El orden de sencillez es:
   lineal, árbol, gradient boosting, bosque y red neuronal. El gradient boosting va antes que el bosque porque ocupa menos y predice más rápido.
3. La regla se aplica al **error**: el MAE en regresión y, en clasificación, 1 − área ROC. Así el 5 % significa lo mismo en los dos objetivos.

**Con qué datos se entrena el modelo final:** con todos los de desarrollo, es decir, los cinco edificios del kit y los seis nuevos. Se guarda también un modelo
**secundario**, el mismo pero entrenado solo con los cinco del kit. No sirve para elegir nada: sirve para medir, en el notebook 09, cuánto aporta ver más edificios.
'''),
("code", r'''
ELEGIDO, MOTIVO = {}, {}
ELEGIDO["regresion"], MOTIVO["regresion"] = M.elegir(pd.DataFrame(res["regresion"]), "mae")
errores_cls = pd.DataFrame(res["clasificacion"]).assign(error_roc=lambda d: 1 - d["roc_auc"], error_roc_desv=lambda d: d["roc_auc_desv"])
ELEGIDO["clasificacion"], MOTIVO["clasificacion"] = M.elegir(errores_cls, "error_roc")
def en_claro(motivo):
    """Cambia los nombres internos de los modelos por los que se leen en las tablas."""
    for clave in sorted(NOMBRES, key=len, reverse=True):
        motivo = re.sub(rf"\b{clave}\b", NOMBRES[clave].lower(), motivo)
    return motivo


display(Markdown("\n".join(f"- **{TAREA[t].capitalize()}: {NOMBRES[ELEGIDO[t]].lower()}.** Motivo: {en_claro(MOTIVO[t])}." for t in ELEGIDO)))
'''),
("md", r'''
**Umbral de clasificación.** El clasificador da una probabilidad, y hay que decidir a partir de cuál se avisa. Los dos errores no cuestan lo mismo: no avisar de
una zona que se va a salir es peor que avisar de más. Por eso se elige el umbral que maximiza **F2**, que da al *recall* el doble de peso que a la precisión.
Se calcula con las predicciones hechas fuera de pliegue, no con las de entrenamiento.
'''),
("code", r'''
umbrales = M.umbral_f2(yc, oof["clasificacion", ELEGIDO["clasificacion"]])
UMBRAL = float(umbrales.loc[umbrales["f2"].idxmax(), "umbral"])
escribir(umbrales.assign(elegido=umbrales["umbral"] == UMBRAL), "08_umbral.csv")
display(umbrales[umbrales["umbral"].isin([0.5, UMBRAL])].set_index("umbral"))
u = umbrales.set_index("umbral")
display(Markdown(
    f"El umbral elegido es **{UMBRAL:.2f}**. Frente a 0,50, el *recall* pasa de {u.loc[0.5, 'recall']:.3f} a {u.loc[UMBRAL, 'recall']:.3f} y la precisión, "
    f"de {u.loc[0.5, 'precision']:.3f} a {u.loc[UMBRAL, 'precision']:.3f}: se escapan menos zonas a cambio de algunos avisos de más."))
'''),
("md", r'''
**La alarma, donde de verdad anticipa.** El objetivo mezcla dos situaciones: zonas que ahora están dentro de la banda y van a salir, y zonas que ya están
fuera y seguirán fuera. La segunda es fácil (la persistencia ya la acierta); la que importa para una alarma temprana es la primera. Se mide aparte, con las
mismas predicciones fuera de pliegue.
'''),
("code", r'''
dentro = (Xc["dist_to_band_c"] == 0).to_numpy()
prob = oof["clasificacion", ELEGIDO["clasificacion"]]
filas = []
for grupo, mascara in (("todas", np.ones(len(yc), bool)), ("dentro de la banda ahora", dentro), ("fuera de la banda ahora", ~dentro)):
    for u_, etiqueta in ((0.5, "0,50"), (UMBRAL, "elegido")):
        m = M.metricas("clasificacion", yc[mascara], prob[mascara], umbral=u_)
        pred = prob[mascara] >= u_
        filas.append({"zonas": grupo, "umbral": etiqueta, "filas": int(mascara.sum()), "positivos": int(yc[mascara].sum()),
                      "sin_aviso": int(((yc[mascara] == 1) & ~pred).sum()), "falsas_alarmas": int(((yc[mascara] == 0) & pred).sum())}
                     | {k: m[k] for k in ("precision", "recall", "f1", "roc_auc")})
alarma = pd.DataFrame(filas)
escribir(alarma, "08_alarma_dentro.csv")
display(alarma.set_index(["zonas", "umbral"]))
a_ = alarma.set_index(["zonas", "umbral"])
d50, del_, todas = a_.loc[("dentro de la banda ahora", "0,50")], a_.loc[("dentro de la banda ahora", "elegido")], a_.loc[("todas", "elegido")]
miles = lambda n: f"{int(n):,}".replace(",", ".")
display(Markdown(
    f"En las zonas que ahora están dentro de la banda (el {100 * dentro.mean():.0f} % de las filas), el F1 con el umbral elegido es **{del_['f1']:.3f}** "
    f"(*recall* {del_['recall']:.3f}, precisión {del_['precision']:.3f}), frente a {todas['f1']:.3f} en todas. Es la medida exigente de la capacidad de "
    f"anticipar, y la persistencia ahí no avisa nunca. Bajar el umbral de 0,50 a {UMBRAL:.2f} evita {miles(d50['sin_aviso'] - del_['sin_aviso'])} "
    f"omisiones a cambio de {miles(del_['falsas_alarmas'] - d50['falsas_alarmas'])} falsas alarmas más."))
'''),
("code", r'''
USAR_AMPLIADO = MEJORA_1M >= 0.05
if USAR_AMPLIADO:
    kit, nuevos_des = M.cargar("p4_trainval_1M"), M.cargar("p4_edificios_nuevos_500k")
else:
    kit, nuevos_des = df, df_nuevos
CONJUNTOS = {"": ("final", "5 edificios del kit y 6 nuevos de desarrollo", pd.concat([kit, nuevos_des], ignore_index=True)),
             "_kit": ("secundario", "solo los 5 edificios del kit", kit)}


def modelo_de(tarea, columnas):
    """El modelo elegido, sin entrenar."""
    if ELEGIDO[tarea] == "hgb_ajustado":
        return clone(AJUSTADO[tarea])
    return (M.catalogo_regresion if tarea == "regresion" else M.catalogo_clasificacion)(columnas)[ELEGIDO[tarea]]


guardados = {}
for sufijo, (papel, descripcion, datos) in CONJUNTOS.items():
    Xf, yf_reg, yf_cls, gf, _, f_ok = M.preparar(datos)
    for tarea, objetivo, (Xa, ya) in (("regresion", "dT_next", (Xf, yf_reg)),
                                     ("clasificacion", "out_of_band_next_1h", (Xf[f_ok], yf_cls[f_ok].astype(int)))):
        nombre = f"p4_{tarea}{sufijo}"
        ruta = M.guardar_modelo(modelo_de(tarea, Xa.columns).fit(Xa, ya), nombre, {
            "objetivo": objetivo, "papel": papel, "tipo": ELEGIDO[tarea],
            "parametros": MEJOR[tarea] | M.PARADA_HGB if ELEGIDO[tarea] == "hgb_ajustado" else "los del catálogo de sbue.modelos",
            "datos": descripcion, "muestras": "data/ampliado" if USAR_AMPLIADO else "data/sample", "filas": int(len(Xa)),
            "edificios": int(gf.nunique()), "variables": list(Xa.columns),
            "umbral": UMBRAL if tarea == "clasificacion" else None}, carpeta=TEMPORAL or M.MODELS)
        guardados[nombre] = {"filas": int(len(Xa)), "mb": round(ruta.stat().st_size / 1024**2, 2)}
        reloj(f"guardado {nombre}")
pd.DataFrame(guardados).T
'''),
("code", r'''
r, c = pd.DataFrame(res["regresion"]).set_index("modelo"), pd.DataFrame(res["clasificacion"]).set_index("modelo")
final = {
    "regresion": {"elegido": ELEGIDO["regresion"], "motivo": MOTIVO["regresion"], "parametros_hgb": MEJOR["regresion"],
                  "mae_validacion": r.loc[ELEGIDO["regresion"], "mae"], "mae_desviacion": r.loc[ELEGIDO["regresion"], "mae_desv"],
                  "mae_nada_cambia": r.loc["nada cambia", "mae"]},
    "clasificacion": {"elegido": ELEGIDO["clasificacion"], "motivo": MOTIVO["clasificacion"], "parametros_hgb": MEJOR["clasificacion"],
                      "umbral": UMBRAL, "roc_auc_validacion": c.loc[ELEGIDO["clasificacion"], "roc_auc"],
                      "f1_validacion": c.loc[ELEGIDO["clasificacion"], "f1"], "f1_persistencia": c.loc["persistencia", "f1"]},
    "datos_finales": "data/ampliado" if USAR_AMPLIADO else "data/sample", "mejora_con_un_millon": MEJORA_1M,
    "modelos": guardados, "rapido": RAPIDO}
escribir(final, "08_modelo_final.json")
'''),
("code", r'''
d = pd.DataFrame(detalle)
d = d[(d["tarea"] == "regresion") & (d["modelo"] != "nada cambia")]
fig, a = plt.subplots(figsize=(13 * CM, 7 * CM), constrained_layout=True)
marcas = dict(zip(["lineal", "arbol", "bosque", "hgb", "hgb_ajustado", "mlp"], "sv^Do*"))
for nombre, g in d.groupby("modelo", sort=False):
    g = g.sort_values("edificio")
    a.plot([e.replace("building_", "") for e in g["edificio"]], g["mae"], marker=marcas[nombre], markersize=5, linewidth=1,
           linestyle="-" if nombre == ELEGIDO["regresion"] else ":", label=CORTO[nombre])
a.set(yscale="log", xlabel="Edificio dejado fuera", ylabel="MAE (°C), escala logarítmica", title="Error en cada edificio que el modelo no ha visto")
a.set_yticks([0.03, 0.05, 0.1, 0.15], ["0.03", "0.05", "0.1", "0.15"])
a.minorticks_off()
a.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False, fontsize=7.5)
guardar(fig, "08_modelos_por_edificio")
peor = d[d["modelo"] == ELEGIDO["regresion"]].sort_values("mae").iloc[-1]
puesto = d.assign(puesto=d.groupby("edificio")["mae"].rank())
puesto = puesto.loc[puesto["modelo"] == ELEGIDO["regresion"], "puesto"]
entre_tres = int((puesto <= 3).sum())
display(Markdown(f"Para el modelo elegido, el edificio más difícil es `{peor['edificio']}` ({peor['mae']:.3f} °C). Queda entre los tres mejores en "
                 f"{entre_tres} de {len(puesto)} edificios"
                 + (": la elección no depende de uno en concreto." if entre_tres == len(puesto) else ", así que la elección depende en parte del edificio.")))
'''),
("md", r'''
## 10. Resumen
'''),
("code", r'''
resumen = pd.DataFrame([
    {"objetivo": "dT_next (regresión)", "modelo elegido": NOMBRES[ELEGIDO["regresion"]],
     "validación por edificio": f"MAE {final['regresion']['mae_validacion']:.3f} ± {final['regresion']['mae_desviacion']:.3f} °C",
     "referencia": f"nada cambia: {final['regresion']['mae_nada_cambia']:.2f} °C"},
    {"objetivo": "out_of_band_next_1h (clasificación)", "modelo elegido": NOMBRES[ELEGIDO["clasificacion"]],
     "validación por edificio": f"área ROC {final['clasificacion']['roc_auc_validacion']:.3f} · F1 {final['clasificacion']['f1_validacion']:.3f}",
     "referencia": f"persistencia: F1 {final['clasificacion']['f1_persistencia']:.3f}"}])
display(resumen.style.hide(axis="index"))
display(Markdown(f"""
**Lo que se lleva el notebook 09:**

1. Dos modelos finales y dos secundarios en `models/`, descritos en `models/p4_modelos.json`. No se vuelven a tocar.
2. El umbral de clasificación, **{UMBRAL:.2f}**, elegido con F2 sobre predicciones fuera de pliegue.
3. Las variables del aire enviado en los pasos anteriores son imprescindibles: sin ellas el error se multiplica por {retardo.set_index('modelo').loc['hgb_ajustado', 'veces_peor_sin']:.1f}.
4. Los modelos generalizan a edificios que no han visto, y más filas de los mismos edificios {'sí' if USAR_AMPLIADO else 'no'} mejoran el resultado de forma apreciable.
5. Las predicciones fuera de pliegue (`results/metrics/08_oof.parquet`), para estudiar en qué zonas falla el modelo.
"""))
reloj("notebook 08 terminado")
'''),
]
