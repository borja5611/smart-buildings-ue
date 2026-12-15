# Registro de la primera simulación

Bloque M1 · 15/12/2026 · PC de Borja (Ryzen 7 7800X3D) · commit `d98fb73` · **terminó sin fallos**.

## Comandos

El trabajo M1-01 (`scripts/smoke_test.py`) ejecutó, en 48 segundos en total:

```
python -m smart_buildings.run_environment --building building_train_1 --weather fairbanks_1
python -m smart_buildings.evaluate --policies transfer pid --buildings building_train_1 --weathers fairbanks_1 --steps 288 --results-dir smart_buildings/results/smoke
```

## Qué imprime `run_environment`

Carga el escenario y describe sus entradas y salidas (copia en `results/logs/M1/run_environment.txt`):

- **Acción discreta, 5 valores:** marcha de las 4 climatizadoras y de la bomba de agua caliente.
- **Acción continua, 92 valores:** 3 por climatizadora, 2 del agua caliente y 2 por cada una de las 39 zonas, con
  su rango físico. El kit etiqueta como «Pa» todo lo que no es temperatura, pero la recirculación, las
  compuertas y las válvulas son fracciones de 0 a 1.
- **Observación, 352 valores:** detallada en [VARIABLES](VARIABLES.md).

## Resultado de la prueba corta

| Política | Recompensa total | Esperado | s/paso |
|---|---|---|---|
| `pid` | −0,17494160309433937 | −0,17494160309433937 | 0,043 |
| `transfer` (v1) | −3,9165 | sin referencia | 0,046 |

`pid` coincide con la referencia en todas las cifras: la instalación es correcta.

**Aviso: 288 pasos son una prueba de humo, no comparable con episodios completos de 8640 pasos.** Ese día es
además un domingo sin ocupación: nadie puede pasar frío ni calor, y gana quien menos gasta. Por eso v1, que
mantiene la banda nocturna, sale peor que `pid`.

## Ficheros generados

En `smart_buildings/results/smoke/building_train_1/fairbanks_1/<política>/` (no versionado). En
`results/kit_runs/smoke/` hay copia de los tres marcados con ●.

| Fichero | Contenido |
|---|---|
| `summary.json` ● | Recompensa total, sus tres componentes y velocidad |
| `overview.png` ● | Resumen gráfico del episodio |
| `rewards.png` ● | Evolución de la recompensa |
| `timeseries.csv` | Recompensa, ocupación y temperatura de cada zona, por paso |
| `reward_components.csv` | Confort, energía y carbono, por paso |
| `ahu_log.csv` y `ahu.png` | Aire exterior, impulsión, marcha y caudal de cada climatizadora |

## Resto del bloque

30 trabajos en 5,9 minutos con 5 terminales; en una sola habrían sido unos 24. Son pocos minutos porque M1 solo
comprueba que todo funciona: 22.464 pasos de simulación, frente a los 2,1 millones de M2. Detalle en
[RESUMEN_M1](../results/logs/M1/RESUMEN_M1.md).
