# Control inteligente de la climatización de edificios

Actividad 2 de aprendizaje automático, Universidad Europea. Basado en el kit del reto *Smart Buildings*.

Climatizar un edificio de oficinas cuesta mucha energía. Este proyecto simula 14 edificios en 6 ciudades, crea con ellos un
dataset de 154 millones de filas y entrena un modelo que **predice la temperatura de cada zona**. Con ese modelo, nuestra política v2
decide cada 5 minutos qué equipos encender. Su puntuación es unas **7 veces más baja (mejor)** que la del mejor controlador de
referencia, y unas 4,6 veces en edificios que nunca había visto.

## Resultados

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

Los modelos de predicción (d, e), el análisis no supervisado, la evaluación final (f) y las conclusiones (g) son de P4 y P5.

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
tablas con `make_scores.py`, `make_comparison.py` y `make_oscillation.py`, y se ejecutan los notebooks por orden. Comandos completos en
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
├── entrega/           notebook de entrega y borradores del informe
├── docs/              guías, decisiones y contratos
├── tests/             pruebas automáticas
└── smart_buildings/   kit oficial; nuestra política v1 está en baselines/transfer_policy.py
```

## Equipo

| Rol | Persona |
|---|---|
| P1 Coordinación · P2 Simulador y datos · P3 Control | Borja |
| P4 Modelos y optimización | Persona 4 |
| P5 Evaluación e informe | Persona 5 |

**Quien continúe debe empezar por el [informe final y guía](docs/INFORME_FINAL.md).** El estado de cada tarea está en el
[tablero](docs/TABLERO.md).

## Licencia

El kit es de los organizadores del reto y se distribuye con licencia Apache 2.0: ver [LICENSE](LICENSE), [NOTICE](NOTICE) y el
[README original](docs/README_kit.md).
