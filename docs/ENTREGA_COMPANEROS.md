# Guía para continuar: P4 y P5

Qué recibís, cómo empezar y qué falta. La entrega en Canvas es el **22/12/2026**.

## Lo esencial

- Simulamos edificios con climatización para crear un dataset. **P4 entrena los modelos; P5 los evalúa y cierra el informe.**
- Cada fila es una zona en un momento: cómo está, qué se hace con ella y qué le pasa después.
- Hay dos objetivos que predecir:

| Objetivo | Tipo | Pregunta |
|---|---|---|
| `dT_next` | Regresión | ¿Cuántos grados cambia la zona en los próximos 5 minutos? |
| `out_of_band_next_1h` | Clasificación | ¿Saldrá de su banda en la próxima hora? (55 % de casos positivos) |

## Empezar en 10 minutos

1. Clonad el repositorio e id a la rama `p1-p2-p3`.
2. Instalad con [INSTALL](INSTALL.md). No hace falta simular nada.
3. Ejecutad esto desde la raíz del repositorio. Está probado y tarda unos segundos:

```python
import sys; sys.path.insert(0, "src")
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold, cross_validate
from sklearn.pipeline import make_pipeline
from sbue.features import construir_features, make_preprocessor

df = pd.read_parquet("data/sample/p4_trainval.parquet")
X, y_reg, y_cls, grupos, info = construir_features(df)

modelo = make_pipeline(make_preprocessor(X.columns), Ridge())
r = cross_validate(modelo, X, y_reg, groups=grupos, cv=GroupKFold(n_splits=5),
                   scoring=("neg_mean_absolute_error", "r2"))
print(-r["test_neg_mean_absolute_error"].mean(), r["test_r2"].mean())
```

Debe salir un error medio de **0,12 °C** y un R² de **0,985**. Suponer que la temperatura no cambia da 0,73 °C. Con
`HistGradientBoostingRegressor` sin ajustar sale 0,058 °C y 0,995. Para clasificar, usad `y_cls` quitando antes los nulos con `y_cls.notna()`.

## Qué datos hay

| Fichero | Filas | Para qué | ¿En git? |
|---|---|---|---|
| `data/sample/p4_trainval.parquet` | 300.000 | Entrenar y validar (5 edificios) | sí |
| `data/sample/p5_test.parquet` | 100.000 | **Solo la evaluación final** (`building_train_7`) | sí |
| `data/sample/firma_termica.parquet` | 323 | Una fila por zona: clustering y anomalías | sí |
| `data/processed/trainval_sample.parquet` | 1.000.000 | Entrenamiento definitivo (38 MB) | no: pedídselo a Borja |
| `data/processed/zona_paso.parquet` | 111,6 millones | Dataset completo (1,9 GB) | no: pedídselo a Borja |

Las columnas están explicadas en [CONTRATO_DATOS](CONTRATO_DATOS.md). Los datos ya están revisados: sin duplicados, sin nulos
inesperados y bien alineados en el tiempo (notebook [05](../notebooks/05_preprocesamiento.ipynb)).

**Usad las cuatro columnas `aire_prev_c`, `aire_prev2_c`, `caudal_prev_w_k` y `superficie_m2`.** El sensor de zona va un paso por detrás: lo que
cambia ahora se debe a la orden anterior, y esas columnas la resumen. Sin ellas, la misma ridge se queda en 0,48 °C. Solo están en
los dos ficheros de `data/sample` para P4 y P5. Comparar con y sin ellas es un buen experimento para el informe.

## Tres reglas que no se pueden romper

1. **`building_train_7` no se toca hasta el final.** Ni para elegir modelos ni para ajustar parámetros.
2. **Se valida por edificio**, con `GroupKFold`. Si se parte al azar, el modelo ve filas casi iguales en los dos lados y
   el resultado sale falsamente bueno.
3. **El escalado va dentro del `Pipeline`**, como en el ejemplo.

## P4 · Modelos y optimización (rúbrica d y e) — 20/12/2026

- [ ] Comparar al menos tres modelos vistos en clase para `dT_next`. Los árboles parten con ventaja, porque el efecto del aire depende
      de que la compuerta esté abierta.
- [ ] Lo mismo para `out_of_band_next_1h`.
- [ ] Ajustar hiperparámetros con búsqueda y `GroupKFold`, y enseñar el error de entrenamiento junto al de validación.
- [ ] Justificar por escrito cada elección.
- [ ] Contar en el informe la política v2 ([una página](POLITICA_V2_RESUMEN.md)): usa un modelo **ya entrenado** para no pasarse de
      temperatura. Está hecha y falta su resultado en el simulador, que llega con el bloque M5.

Cada experimento cambia **una sola cosa** y tiene su ficha ([plantilla](../experimentos/EXP-000_plantilla.md)).

## P5 · Evaluación e informe (rúbrica f y g) — 21/12/2026

- [ ] Agrupar zonas con `firma_termica.parquet` y añadir el grupo como variable. Así se combinan modelos supervisados y no supervisados, que
      el enunciado valora.
- [ ] Evaluar el modelo final **una sola vez** en `building_train_7`: MAE, RMSE y R²; matriz de confusión, F1 y curva ROC.
- [ ] Analizar dónde falla: por política, por clima y en los saltos bruscos.
- [ ] Conclusiones: qué funciona, qué no, límites y mejoras.
- [ ] Informe PDF de 8 a 12 páginas, **sin código**. Los apartados 1, 2, 3 y 7 ya tienen borrador en `entrega/informe/`.
- [ ] Antes de entregar, hacer público el repositorio y poner su enlace en el PDF.

## Lo que conviene saber de los datos

- **El cambio de temperatura suele ser mínimo, con saltos enormes.** El 61 % no llega a 0,1 °C, pero uno de cada mil supera los 14 °C.
  Dad MAE y RMSE. Los saltos son reales: los provocan los equipos.
- **`all_off` es muy distinto al resto:** sin climatizar hay zonas a 74 °C. Probad también sin esos episodios.
- **Cada edificio se ha visto en una sola época del año por ciudad.** Es una limitación que hay que citar. El bloque M4 la
  reduce con 8 edificios y 18 climas nuevos; **todavía no está simulado**.
- Las conclusiones completas están en la última sección del notebook [04](../notebooks/04_eda.ipynb).

## Probar una política nueva en el simulador

1. Registradla en `POLICY_MAP`, como `transfer`. La interfaz está en [CONTRATO_INTERFAZ](CONTRATO_INTERFAZ.md).
2. Prueba rápida de un día:
   `python -m smart_buildings.evaluate --policies mi_politica --buildings building_train_8 --weathers atlanta_1 --steps 288`
3. Evaluación completa: añadid en `src/sbue/jobs.py` una función como `_m3`, con vuestra política y otra carpeta de resultados, y
   registradla en `BLOCKS`. Se lanza con `python scripts/run_block.py NOMBRE --worker k --of N`. En el PC de Borja, los 30 escenarios deberían tardar
   alrededor de una hora con 8 terminales.

**Comparad siempre con `results/metrics/puntuaciones.csv`**, no con `baseline_returns.json`: ese fichero es de una versión anterior
del simulador (notebook [00](../notebooks/00_problema_y_metrica.ipynb), sección 7).

## Dónde está cada cosa

Los notebooks ya están guardados con sus resultados: **basta con abrirlos**. Si los ejecutáis sin el dataset completo, usan una
muestra de un solo día y sobrescriben las figuras de `results/figures/`.

| Necesito… | Está en… |
|---|---|
| El problema y la métrica | notebook `00` |
| Cómo son los datos y qué se ve en ellos | notebooks `03` y `04` |
| Preprocesamiento y particiones | notebook `05` y `src/sbue/features.py` |
| La política v2 y su modelo entrenado | [una página](POLITICA_V2_RESUMEN.md) y `models/termico_v2.json` |
| La política v1 | [una página](POLITICA_V1_RESUMEN.md), [detalle](POLITICA_V1.md) y notebook `06` |
| Por qué se decidió algo | [DECISIONES](DECISIONES.md) |
| Quién hace qué y para cuándo | [TABLERO](TABLERO.md) |
