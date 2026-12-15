# Resumen de M1

**Resultado: HECHO**

- Fecha: 15/12/2026 09:23 · Máquina: PCBORJA
- Terminales (N): 5
- Duración real: 5.9 min (en un solo proceso habrían sido ≈ 24.3 min)
- RAM pico de un trabajo: 897 MB

## Comprobaciones

| Comprobación | Esperado | Obtenido | Resultado |
|---|---|---|---|
| Smoke pid (total, 288 pasos) | -0.174942 | -0.174942 (dif. 0.0e+00) | OK |
| pytest -m sim | en verde | en verde | OK |
| K y V de los 6 edificios | tabla 2.3 | 6 edificios | OK |
| Determinismo (576 pasos) | True | True | OK |
| 15 episodios con alineación < 1e-4 K | 15 | 15 (peor 1.5e-05 K) | OK |
| v1 en building_train_8/phoenix_4 (media, 2016 pasos) | -0.05844 | -0.058464 (dif. 2.4e-05) | OK |
| v1 en building_train_1/fairbanks_1 (media, 2016 pasos) | -0.23948 | -0.243885 (dif. 4.4e-03) | OK plataforma |
| v1 en building_train_4/denver_2 (media, 2016 pasos) | -0.03694 | -0.0375578 (dif. 6.2e-04) | OK plataforma |
| v1 en building_train_2/singapore_1 (media, 2016 pasos) | -0.02358 | -0.0235833 (dif. 3.3e-06) | OK |
| pid_water en building_train_8/phoenix_4 (media, 2016 pasos) | -0.14179 | -0.141786 (dif. 4.5e-06) | OK |
| pid_water en building_train_1/fairbanks_1 (media, 2016 pasos) | -0.37867 | -0.378666 (dif. 4.1e-06) | OK |
| Notebook de entrega | ejecutado | ejecutado | OK |

## Trabajos

| Trabajo | Estado | Terminal | Minutos | RAM pico (MB) |
|---|---|---|---|---|
| M1-01 | hecho | 3 | 0.8 | 587 |
| M1-02 | hecho | 4 | 1.1 | 757 |
| M1-03 | hecho | 3 | 0.5 | 897 |
| M1-04 | hecho | 5 | 0.6 | 432 |
| M1-05 | hecho | 5 | 0.2 | 409 |
| M1-06 | hecho | 1 | 0.2 | 412 |
| M1-07 | hecho | 2 | 0.2 | 413 |
| M1-08 | hecho | 4 | 0.2 | 411 |
| M1-09 | hecho | 5 | 0.2 | 409 |
| M1-10 | hecho | 3 | 0.2 | 410 |
| M1-11 | hecho | 1 | 0.2 | 411 |
| M1-12 | hecho | 2 | 0.2 | 411 |
| M1-13 | hecho | 4 | 0.2 | 410 |
| M1-14 | hecho | 5 | 0.2 | 412 |
| M1-15 | hecho | 1 | 0.4 | 550 |
| M1-16 | hecho | 2 | 0.3 | 547 |
| M1-17 | hecho | 1 | 0.3 | 516 |
| M1-18 | hecho | 2 | 0.3 | 515 |
| M1-19 | hecho | 4 | 0.3 | 516 |
| M1-20 | hecho | 3 | 1.0 | 422 |
| M1-21 | hecho | 4 | 1.0 | 412 |
| M1-22 | hecho | 5 | 1.9 | 548 |
| M1-23 | hecho | 5 | 1.7 | 552 |
| M1-24 | hecho | 3 | 2.6 | 668 |
| M1-25 | hecho | 4 | 2.6 | 660 |
| M1-26 | hecho | 1 | 3.3 | 740 |
| M1-27 | hecho | 2 | 3.4 | 742 |
| M1-28 | hecho | 3 | 0.2 | 517 |
| M1-29 | hecho | 2 | 0.0 | 5 |
| M1-30 | hecho | 1 | 0.0 | 104 |

## Ficheros generados

- `data/raw_mini`
- `data/sample/zona_paso.parquet`
- `results/logs/M1/entrega.ok`
- `results/logs/M1/pytest_sim.ok`
- `results/metrics/determinismo.csv`
- `results/metrics/edificios.csv`
- `results/metrics/short_compare.csv`
- `results/metrics/smoke.csv`
- `results/metrics/velocidad.csv`

## Siguiente paso

Siguiente paso: «M1 terminado, reanuda». Procesará los resultados y anunciará M2.
