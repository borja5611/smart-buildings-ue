# Control inteligente de la climatización de edificios

Actividad 2 de aprendizaje automático, Universidad Europea. Basado en el kit del reto *Smart Buildings*.

Climatizar un edificio de oficinas cuesta mucha energía. Este proyecto simula 14 edificios en 6 ciudades, crea con ellos un
dataset de 154 millones de filas y entrena modelos que **predicen la temperatura de cada zona** y avisan de las que van a salir de su
banda de confort. Con un modelo térmico aprendido de esos datos, nuestra política v2 decide cada 5 minutos qué equipos encender. Su
puntuación es unas **7 veces más baja (mejor)** que la del mejor controlador de referencia, y unas 4,6 veces en edificios que nunca
había visto; en el kit, gasta un 67 % menos en dólares.

## Resultados en una tabla

<!-- generado:informe -->
El informe completo está en [`entrega/VAL_PGIA02_UA2_AA01_Grupal_22221841_BORRADOR.pdf`](entrega/VAL_PGIA02_UA2_AA01_Grupal_22221841_BORRADOR.pdf). Hay también una versión compacta, de 12 páginas en total: [`entrega/VAL_PGIA02_UA2_AA01_Grupal_22221841_V2_BORRADOR.pdf`](entrega/VAL_PGIA02_UA2_AA01_Grupal_22221841_V2_BORRADOR.pdf). Son borradores hasta que estén los nombres del equipo en `entrega/equipo.json`.
<!-- /generado:informe -->
Estas cifras salen de [`results/metrics/informe_numeros.json`](results/metrics/informe_numeros.json), que se calcula a partir de los
resultados de los notebooks. Con los datos de test no se eligió ni se ajustó ningún modelo, variable ni umbral. Dos matices, declarados en
[`docs/DECISIONES.md`](docs/DECISIONES.md): el edificio del kit reservado se usó para comprobar tres hipótesis del análisis exploratorio, así
que la evaluación independiente es la de los edificios nuevos y Minneapolis (D71); y el test se abrió dos veces, la segunda tras retirar dos
variables que no se conocen en el momento de predecir (D68, comparación en el notebook 09).

<!-- generado:resultados -->
| Tarea | Resultado | Referencia sencilla | Dónde |
|---|---|---|---|
| **Regresión:** cambio de temperatura de una zona en 5 minutos | Gradient boosting ajustado: error medio de **0,034 °C** con edificios y clima nuevos, el test independiente (0,041 °C en validación) | Suponer que nada cambia: 0,321 °C | [notebook 08](notebooks/08_modelos.ipynb), [09](notebooks/09_evaluacion.ipynb) |
| **Clasificación:** ¿saldrá la zona de su banda en la hora siguiente? | Gradient boosting ajustado: F1 de **0,974** y área ROC de 0,998 en el test independiente; F1 de 0,907 contando solo las zonas que aún están dentro de la banda | Persistencia: F1 de 0,854, y no avisa de ninguna de las que están dentro | [notebook 08](notebooks/08_modelos.ipynb), [09](notebooks/09_evaluacion.ipynb) |
| **Comprobación secundaria:** edificio del kit reservado | Error de 0,052 °C y F1 de 0,975 | 0,854 °C y F1 de 0,852 | [notebook 09](notebooks/09_evaluacion.ipynb) |
| **No supervisado:** grupos de zonas y anomalías | 2 grupos (silueta de 0,45) y 9 zonas singulares (el 3 % más raro, no averías); usar el grupo como variable cambia el error un +1,5 % | — | [notebook 09](notebooks/09_evaluacion.ipynb) |
| **Control:** política v2 en 30 escenarios de 30 días | Puntuación media de **0,0077** (menor es mejor); gana en 30 de 30 y cuesta un 67 % menos en dólares | Mejor referencia del kit: 0,0579 | [notebook 07](notebooks/07_politica_v2.ipynb) |
<!-- /generado:resultados -->

![Validación de los modelos, dejando un edificio fuera cada vez](results/figures/08_modelos_comparacion.png)

![Evaluación final del modelo de regresión en los datos de test](results/figures/09_eval_regresion.png)

## Resultados de control

Puntuación en 30 escenarios (6 edificios × 5 climas), con 30 días simulados en cada uno. **Menor es mejor:** suma el malestar de las
personas (60 %), el coste de la energía (20 %) y las emisiones (20 %).

| Política | Qué es | Media | Peor escenario |
|---|---|---|---|
| **v2** | Modelo térmico entrenado + elección de la mejor acción | **0,0077** | **0,0481** |
| v1 | Nuestras reglas, sin modelo | 0,0531 | 0,1736 |
| `pid_water` | Mejor referencia del kit | 0,0579 | 0,3018 |
| `fixed_setpoint` | Consigna fija | 0,0671 | 0,2126 |
| `pid` | Control proporcional | 0,0707 | 0,1876 |
| `bang_bang` | Todo o nada | 0,2415 | 0,3278 |

- **v2 gana a v1 y a `pid_water` en los 30 escenarios**, y también en los 36 con edificios o climas nuevos (0,0109 frente a 0,0384 y 0,0506).
- **v1 no supera a `pid_water` de forma concluyente:** gana en 18 de 30 y el intervalo de la diferencia contiene el cero.
- **Una versión posterior, v3, se descartó:** mejora un 2,4 % en el kit, pero nada en edificios nuevos ([informe](docs/v3/INFORME_V3.md)).
- **La puntuación de v2 está comprobada** con el evaluador oficial, que da exactamente la misma, y con la versión anterior del simulador.
- Todas las políticas se han medido con la misma versión del simulador. Los valores que publica el kit son de una versión
  anterior y salen algo más bajos (`pid_water`, 0,0541). Con esa versión los reproducimos en los 20 casos comprobados.

![Puntuación media de cada política en los 30 escenarios](results/figures/07_resumen.png)

Detalle en los notebooks [06](notebooks/06_politica_v1.ipynb) y [07](notebooks/07_politica_v2.ipynb), y en
[`v1_vs_baselines.csv`](results/metrics/v1_vs_baselines.csv).

## Notebooks

Están guardados con sus resultados: basta con abrirlos.

| Notebook | Contenido | Rúbrica | Rol |
|---|---|---|---|
| [00](notebooks/00_problema_y_metrica.ipynb) | El problema y cómo se puntúa | a | P1 |
| [01](notebooks/01_entorno_y_simulador.ipynb) | Entorno y simulador | a | P2 |
| [02](notebooks/02_variables_y_metadatos.ipynb) | Qué se mide y qué se controla | a, b | P2 |
| [03](notebooks/03_dataset.ipynb) | Cómo se ha creado el dataset | b | P2 |
| [04](notebooks/04_eda.ipynb) | Análisis exploratorio e hipótesis | b | P2 |
| [05](notebooks/05_preprocesamiento.ipynb) | Preprocesamiento y particiones | c | P2 |
| [06](notebooks/06_politica_v1.ipynb) | Política v1, con reglas | base de d–f | P3 |
| [07](notebooks/07_politica_v2.ipynb) | Política v2, con un modelo entrenado | d, f | P3 |
| [08](notebooks/08_modelos.ipynb) | Cinco modelos por objetivo, ajuste de hiperparámetros, sobreajuste y modelos finales | d, e | P4 |
| [09](notebooks/09_evaluacion.ipynb) | Grupos de zonas, anomalías, evaluación final en test y análisis de errores | f, g | P5 |

Los notebooks 08 y 09 no simulan nada: trabajan con las muestras de `data/`. Para ejecutarlos de nuevo (PowerShell, desde la raíz):

```powershell
.\.venv\Scripts\python.exe -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/08_modelos.ipynb
.\.venv\Scripts\python.exe -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/09_evaluacion.ipynb
```

El 08 tarda cerca de una hora y el 09, unos minutos. Usan el kernel `sbue`, que se registra al [instalar](docs/INSTALL.md). El 09 comprueba
antes de evaluar que los modelos son los mismos que cuando se abrió el test (`results/metrics/09_sello.json`). Para una prueba corta, que no
cambia ningún resultado guardado, se pone `$env:SBUE_RAPIDO = "1"` y se cambia `--inplace` por `--output-dir` con una carpeta temporal.

## Técnicas y temario

| Técnica | Unidad | Dónde |
|---|---|---|
| Regresión lineal con regularización (Ridge) y regresión logística | U2 | Notebook 08 |
| Árbol de decisión, bosque aleatorio (*bagging*) y *gradient boosting* | U2 | Notebook 08 |
| Red neuronal (perceptrón multicapa) | U2 | Notebook 08 |
| K-means, número de grupos (codo y silueta) y agrupamiento jerárquico (Ward) | U3 | Notebook 09 |
| *Isolation forest* para detectar anomalías | U3 | Notebook 09 |
| Proceso de decisión de Markov: estado, acción y recompensa. La política v2 es control basado en un modelo; el aprendizaje por refuerzo queda como siguiente paso | U4 | Notebooks 00 y 07 |
| Validación cruzada por grupos, métricas, fugas de información y *pipelines* | U5 | Notebooks 05, 08 y 09 |
| Búsqueda en rejilla y aleatoria, validación anidada, curvas de validación y de aprendizaje | U5 | Notebook 08 |
| Ensembles, deriva de datos, despliegue con respaldo y registro de experimentos | U6 | Notebooks 07 a 09, [`experimentos/`](experimentos/) y [decisiones](docs/DECISIONES.md) |

## Instalar

Hace falta **Python 3.12** exactamente. En Windows (PowerShell):

```powershell
git clone https://github.com/borja5611/smart-buildings-ue.git
cd smart-buildings-ue
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -m "not sim"
```

Con el ZIP de la entrega no hace falta `git clone`: se descomprime, se entra en la carpeta y se siguen los demás pasos. Todo funciona sin
`.git`; el único script que necesita la historia del kit (`check_kit_version.py`) la descarga en una carpeta temporal. Sin el dataset
completo, unas pocas pruebas se saltan solas (las que leen episodios grabados de `data/raw`) y las demás deben pasar.

Para macOS y Linux, y si algo falla: [INSTALL](docs/INSTALL.md).

## Datos

No hay datos externos: todo sale del simulador. En `data/sample/` hay muestras listas para entrenar (53 MB) y en `data/ampliado/`, otras con 1,5 millones de filas (76 MB). El dataset completo ocupa unos 14 GB y no está en git. Más información en [data/README](data/README.md) y en el
[contrato de datos](docs/CONTRATO_DATOS.md).

## Reproducirlo todo

Los resultados se obtienen en bloques de simulaciones que se reparten entre varias terminales. Cada terminal ejecuta
`python scripts/run_block.py BLOQUE --worker k --of N`, con `k` de 1 a `N`. Si se corta, se repite el mismo comando y continúa donde estaba.

| Orden | Bloque | Qué hace | Duración en nuestro PC |
|---|---|---|---|
| 1 | M1 | Pruebas cortas y mini-dataset | 6 min (N = 5) |
| 2 | M2 | Dataset: 240 episodios de 30 días | 5,5 h (N = 8) |
| 3 | — | `python scripts/train_thermal.py`: entrena el modelo de v2 | 3 min |
| 4 | M3 | v1 con el programa oficial, 30 escenarios | 50 min (N = 12) |
| 5 | M4 | Edificios y climas nuevos. Antes: `python scripts/prepare_extension.py` | 4,7 h de cálculo (N = 12) |
| 6 | M5 | v2 en los 66 escenarios | 2 h (N = 12) |
| 7 | M6 | Variantes de v2, para saber qué aporta cada pieza | 2,5 h (N = 12) |
| 8 | S1 y M9 | v3: datos para aprender el arranque y medición completa | 4,7 h (N = 8) |
| 9 | M8 | v2 con el evaluador oficial y con el simulador anterior | 1,5 h (N = 8) |

Cada bloque se cierra con `python scripts/block_status.py BLOQUE --finalize`, que comprueba los resultados. Después se calculan las
tablas con `make_scores.py`, `make_comparison.py` y `make_oscillation.py`, y se ejecutan los notebooks por orden. Dos scripts más, que no
simulan y tardan menos de un minuto, leen los episodios grabados: `evaluar_termico.py` mide el error prospectivo del modelo térmico de v2 y
`energia_politicas.py` da el coste en dólares, los kWh y el carbono de v2 y de la mejor referencia. Comandos completos en
[RUNBOOK](docs/RUNBOOK.md); cuántas terminales usar, en [PLAN_RECURSOS](docs/PLAN_RECURSOS.md).

## Estructura

```
├── notebooks/         análisis, por orden
├── src/sbue/          nuestro código: datos, modelo térmico y política v2
├── scripts/           simulaciones, tablas y comprobaciones
├── models/            modelos entrenados
├── data/              muestras versionadas y explicación del dataset
├── results/           métricas, figuras y registros de cada bloque
├── experimentos/      una ficha por experimento
├── entrega/           informe PDF, su generador, borradores y notebook de entrega
├── docs/              guías, decisiones y contratos
├── tests/             pruebas automáticas
└── smart_buildings/   kit oficial; nuestra política v1 está en baselines/transfer_policy.py
```

## Equipo

<!-- generado:equipo -->
| Persona | Roles | Aportaciones |
|---|---|---|
| Borja Andrés Sabio | P1 · Coordinación e integración, P2 · Simulador y datos, P3 · Control | Coordinación e integración; instalación del simulador, generación del dataset, EDA y preprocesamiento; políticas de control v1, v2 y v3. |
| *por completar* | P3 · Revisión y pruebas | *por completar* |
| *por completar* | P4 · Modelos y optimización | *por completar* |
| *por completar* | P5 · Evaluación e informe | *por completar* |
<!-- /generado:equipo -->

Quién hizo qué, con sus ficheros: [reparto de tareas](entrega/informe/07_reparto_tareas.md).

El estado de cada tarea está en el [tablero](docs/TABLERO.md) y las decisiones, en [`docs/DECISIONES.md`](docs/DECISIONES.md).

## Licencia

El kit es de los organizadores del reto y se distribuye con licencia Apache 2.0: ver [LICENSE](LICENSE), [NOTICE](NOTICE) y el
[README original](docs/README_kit.md).
