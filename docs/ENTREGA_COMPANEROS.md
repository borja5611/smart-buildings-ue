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

- Ya hay un resultado que enseñar: la **política v2** usa un modelo entrenado y puntúa 0,0077, frente a 0,0579 de la mejor referencia (menor es mejor).
  Gana en los 66 escenarios probados.
- **No tenéis que simular nada.** Todo lo necesario para P4 y P5 está en el repositorio.

## Empezar en 10 minutos

1. Clonad el repositorio e id a la rama `p1-p2-p3`.
2. Instalad con [INSTALL](INSTALL.md).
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

| Fichero en `data/sample/` | Filas | Para qué |
|---|---|---|
| `p4_trainval.parquet` | 300.000 | Entrenar y validar: los 5 edificios del kit |
| `p4_edificios_nuevos.parquet` | 200.000 | Entrenar con más variedad: otros 6 edificios |
| `p5_test.parquet` | 100.000 | **Solo la evaluación final:** `building_train_7` |
| `p5_edificios_nuevos.parquet` | 80.000 | **Solo la evaluación final:** 2 edificios nuevos y el clima de Minneapolis, que no está en ningún otro fichero |
| `firma_termica.parquet` | 323 zonas | Clustering y anomalías |

Todos están en git, tienen las mismas columnas y están revisados: sin duplicados, sin nulos inesperados y bien alineados en el tiempo
(notebook [05](../notebooks/05_preprocesamiento.ipynb)). Las columnas están explicadas en [CONTRATO_DATOS](CONTRATO_DATOS.md).

Si queréis más filas, pedidle a Borja `data/processed/trainval_sample.parquet` (un millón, 38 MB) o el dataset completo (154 millones, 3 GB).

**Usad las cuatro columnas `aire_prev_c`, `aire_prev2_c`, `caudal_prev_w_k` y `superficie_m2`.** El sensor de zona va un paso por detrás: lo que
cambia ahora se debe a la orden anterior, y esas columnas la resumen. Sin ellas, la misma ridge se queda en 0,48 °C. `construir_features` las usa
solo. Comparar con y sin ellas es un buen experimento para el informe.

## Tres reglas que no se pueden romper

1. **Los ficheros `p5_…` no se tocan hasta el final.** Ni para elegir modelos ni para ajustar parámetros.
2. **Se valida por edificio**, con `GroupKFold`. Si se parte al azar, el modelo ve filas casi iguales en los dos lados y
   el resultado sale falsamente bueno.
3. **El escalado va dentro del `Pipeline`**, como en el ejemplo.

## P4 · Modelos y optimización (rúbrica d y e) — 20/12/2026

Vuestro notebook: `notebooks/08_modelos.ipynb`.

- [ ] Comparar al menos tres modelos vistos en clase para `dT_next`. Los árboles parten con ventaja, porque el efecto del aire depende
      de que la compuerta esté abierta.
- [ ] Lo mismo para `out_of_band_next_1h`.
- [ ] Ajustar hiperparámetros con búsqueda y `GroupKFold`, y enseñar el error de entrenamiento junto al de validación.
- [ ] Ver si con más edificios se generaliza mejor: entrenad con los 5 del kit y probad en los 6 nuevos, y luego validad con los 11. Como punto de
      partida, `HistGradientBoosting` entrenado solo con los 5 falla 0,039 °C en los nuevos; suponer que nada cambia, 0,27 °C.
- [ ] Justificar por escrito cada elección.

La política v2 ya está hecha y medida ([una página](POLITICA_V2_RESUMEN.md), notebook [07](../notebooks/07_politica_v2.ipynb)). Enlaza con vuestra parte, porque
compara cuatro modelos con validación por edificio. Citadla en el apartado d.

Cada experimento cambia **una sola cosa** y tiene su ficha ([plantilla](../experimentos/EXP-000_plantilla.md)).

## P5 · Evaluación e informe (rúbrica f y g) — 21/12/2026

Vuestro notebook: `notebooks/09_evaluacion.ipynb`.

- [ ] Agrupar zonas con `firma_termica.parquet` y añadir el grupo como variable. Así se combinan modelos supervisados y no supervisados, que
      el enunciado valora.
- [ ] Evaluar el modelo final **una sola vez** en los dos ficheros `p5_…`: MAE, RMSE y R²; matriz de confusión, F1 y curva ROC.
- [ ] Analizar dónde falla: por política, por clima y en los saltos bruscos.
- [ ] Resultados de las políticas: ya están en `results/metrics/comparacion_pareada.csv` y en las figuras `results/figures/07_*.png`.
- [ ] Conclusiones: qué funciona, qué no, límites y mejoras.
- [ ] Informe PDF de 8 a 12 páginas, **sin código**. Los apartados 1, 2, 3 y 7 ya tienen borrador en `entrega/informe/`, con los resultados finales.
- [ ] Antes de entregar, hacer público el repositorio y poner su enlace en el PDF.

## Lo que conviene saber de los datos

- **El cambio de temperatura suele ser mínimo, con saltos enormes.** El 61 % no llega a 0,1 °C, pero uno de cada mil supera los 14 °C.
  Dad MAE y RMSE. Los saltos son reales: los provocan los equipos.
- **`all_off` es muy distinto al resto:** sin climatizar hay zonas a 74 °C. Probad también sin esos episodios.
- **Cada edificio se ha visto en una sola época del año por ciudad.** Es una limitación que hay que citar. Los edificios nuevos la
  reducen, pero no la eliminan.
- **En los edificios nuevos los cambios son más suaves** (0,27 °C de media frente a 0,73). En parte es porque no incluyen las políticas más bruscas, pero con las mismas
  políticas también lo son (0,27 frente a 0,54). Un error más bajo ahí no significa que el modelo sea mejor: comparadlo con suponer que nada cambia.
- **Todo es simulado.** Los edificios nuevos salen del mismo generador que los del kit.
- Las conclusiones del análisis están en la última sección del notebook [04](../notebooks/04_eda.ipynb).

## Opcional: mejorar la política v2

No hace falta para la nota: queda poco margen, porque el 97 % de su puntuación ya es gasto y no malestar. Si P4 quiere intentarlo:

1. Añadid vuestra variante a `VARIANTES`, en `src/sbue/policy_v2.py`. El nombre debe empezar por `v2_`.
2. Probadla en el gemelo, sin simular (medio minuto por escenario). **Necesita los episodios grabados**, que no están en git (`data/raw`, 5 GB):
   `python scripts/evaluate_twin.py --policies v2 v2_mia --buildings building_train_8`
3. Si mejora, poned su nombre en `EXPERIMENTOS`, en `src/sbue/jobs.py`, en lugar de `v2_arranque`, y lanzad el bloque M7:
   `python scripts/run_block.py M7 --worker k --of N`. Son 25 episodios, unos 40 minutos con 12 terminales en el PC de Borja.
4. `python scripts/block_status.py M7 --finalize` la compara con v2.

Para un experimento completamente distinto, escribid en `jobs.py` una función como `_m7` y registradla en `BLOCKS`. La interfaz de una política está en
[CONTRATO_INTERFAZ](CONTRATO_INTERFAZ.md).

**Comparad siempre con `results/metrics/puntuaciones.csv`**, no con `baseline_returns.json`: ese fichero es de una versión anterior
del simulador (notebook [00](../notebooks/00_problema_y_metrica.ipynb), sección 7).

## Dónde está cada cosa

Los notebooks ya están guardados con sus resultados: **basta con abrirlos**. Si los ejecutáis sin el dataset completo, algunos usan una
muestra de un solo día y sobrescriben las figuras de `results/figures/`. El 07 no necesita el dataset.

| Necesito… | Está en… |
|---|---|
| Los resultados en un vistazo | [README](../README.md) |
| El problema y la métrica | notebook `00` |
| Cómo son los datos y qué se ve en ellos | notebooks `03` y `04` |
| Preprocesamiento y particiones | notebook `05` y `src/sbue/features.py` |
| La política v2 y su modelo entrenado | [una página](POLITICA_V2_RESUMEN.md), notebook `07` y `models/termico_v2.json` |
| La política v1 | [una página](POLITICA_V1_RESUMEN.md), [detalle](POLITICA_V1.md) y notebook `06` |
| Por qué se decidió algo | [DECISIONES](DECISIONES.md) |
| Quién hace qué y para cuándo | [TABLERO](TABLERO.md) |
