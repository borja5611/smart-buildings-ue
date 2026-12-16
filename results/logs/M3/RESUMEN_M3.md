# Resumen de M3

**Resultado: HECHO**

- Fecha: 16/12/2026 11:43 · Máquina: PCBORJA
- Terminales (N): 12
- Duración real: 49.4 min (en un solo proceso habrían sido ≈ 417.2 min)
- RAM pico de un trabajo: 870 MB

## Comprobaciones

| Comprobación | Esperado | Obtenido | Resultado |
|---|---|---|---|
| Escenarios con 8640 pasos | 30 | 30 (pasos: [8640]) | OK |
| score_leaderboard.py | código 0 | código 0 | OK |
| collect_results.py | código 0 | código 0 | OK |
| Puntuación de v1 (menor es mejor) | — | 0.05311 | INFO |
| Peor escenario de v1 | — | building_train_1/fairbanks_1 (0.17360) | INFO |
| Referencia bang_bang, publicada (simulador de octubre) | — | 0.22520 | INFO |
| Referencia bang_bang, M2 (mismo simulador que v1) | — | 0.24150 | INFO |
| Referencia fixed_setpoint, publicada (simulador de octubre) | — | 0.06592 | INFO |
| Referencia fixed_setpoint, M2 (mismo simulador que v1) | — | 0.06708 | INFO |
| Referencia pid, publicada (simulador de octubre) | — | 0.06736 | INFO |
| Referencia pid, M2 (mismo simulador que v1) | — | 0.07068 | INFO |
| Referencia pid_water, publicada (simulador de octubre) | — | 0.05414 | INFO |
| Referencia pid_water, M2 (mismo simulador que v1) | — | 0.05787 | INFO |

## Trabajos

| Trabajo | Estado | Terminal | Minutos | RAM pico (MB) |
|---|---|---|---|---|
| M3-01 | hecho | 7 | 12.4 | 616 |
| M3-02 | hecho | 8 | 12.4 | 624 |
| M3-03 | hecho | 9 | 12.2 | 622 |
| M3-04 | hecho | 10 | 12.2 | 641 |
| M3-05 | hecho | 1 | 12.3 | 630 |
| M3-06 | hecho | 1 | 22.4 | 843 |
| M3-07 | hecho | 2 | 22.4 | 853 |
| M3-08 | hecho | 3 | 23.0 | 844 |
| M3-09 | hecho | 4 | 23.0 | 855 |
| M3-10 | hecho | 5 | 22.9 | 870 |
| M3-11 | hecho | 11 | 17.1 | 774 |
| M3-12 | hecho | 12 | 16.6 | 778 |
| M3-13 | hecho | 11 | 16.6 | 757 |
| M3-14 | hecho | 12 | 16.8 | 762 |
| M3-15 | hecho | 6 | 17.0 | 781 |
| M3-16 | hecho | 6 | 17.2 | 765 |
| M3-17 | hecho | 7 | 17.2 | 784 |
| M3-18 | hecho | 8 | 17.0 | 759 |
| M3-19 | hecho | 9 | 17.5 | 777 |
| M3-20 | hecho | 10 | 17.5 | 787 |
| M3-21 | hecho | 2 | 7.7 | 560 |
| M3-22 | hecho | 3 | 7.5 | 555 |
| M3-23 | hecho | 4 | 7.5 | 569 |
| M3-24 | hecho | 5 | 7.6 | 561 |
| M3-25 | hecho | 11 | 7.9 | 574 |
| M3-26 | hecho | 12 | 6.7 | 548 |
| M3-27 | hecho | 7 | 6.6 | 525 |
| M3-28 | hecho | 8 | 6.7 | 550 |
| M3-29 | hecho | 9 | 6.7 | 547 |
| M3-30 | hecho | 10 | 6.7 | 550 |

## Ficheros generados

- `smart_buildings/results/full_v1`

## Salida de score_leaderboard.py

```
=== transfer: LEADERBOARD SCORE = 0.05311 over 30 scenarios  (lower is better) ===

reference baselines on the same scenarios (same metric, lower is better):
  pid_water  0.05414
  fixed_setpoint 0.06592
  pid        0.06736
  bang_bang  0.22520

-- diagnostic only, NOT the metric (the leaderboard never groups) --
weather            n     mean      min      max  best baseline
phoenix_8          1  0.01457  0.01457  0.01457  fixed_setpoint
fairbanks_5        1  0.01460  0.01460  0.01460  pid_water
fairbanks_4        1  0.01529  0.01529  0.01529  fixed_setpoint
denver_6           1  0.01792  0.01792  0.01792  pid_water
denver_7           1  0.01956  0.01956  0.01956  pid_water
singapore_1        1  0.02316  0.02316  0.02316  fixed_setpoint
singapore_7        1  0.02519  0.02519  0.02519  fixed_setpoint
atlanta_3          1  0.02544  0.02544  0.02544  pid_water
atlanta_6          1  0.02576  0.02576  0.02576  fixed_setpoint
singapore_8        1  0.02802  0.02802  0.02802  fixed_setpoint
atlanta_2          1  0.02867  0.02867  0.02867  pid_water
singapore_4        1  0.02952  0.02952  0.02952  fixed_setpoint
atlanta_5          1  0.02993  0.02993  0.02993  fixed_setpoint
singapore_3        1  0.03027  0.03027  0.03027  fixed_setpoint
denver_2           1  0.04143  0.04143  0.04143  pid_water
denver_5           1  0.04735  0.04735  0.04735  pid_water
singapore_6        1  0.04822  0.04822  0.04822  fixed_setpoint
phoenix_6          1  0.05419  0.05419  0.05419  pid_water
phoenix_3          1  0.05481  0.05481  0.05481  pid_water
phoenix_1          1  0.06234  0.06234  0.06234  pid_water
atlanta_8          1  0.06533  0.06533  0.06533  pid_water
phoenix_4          1  0.06773  0.06773  0.06773  pid_water
fairbanks_2        1  0.07463  0.07463  0.07463  pid_water
fairbanks_7        1  0.07587  0.07587  0.07587  pid_water
denver_8           1  0.08384  0.08384  0.08384  pid_water
phoenix_5          1  0.09106  0.09106  0.09106  fixed_setpoint
denver_3           1  0.10679  0.10679  0.10679  pid_water
atlanta_1          1  0.10843  0.10843  0.10843  pid_water
fairbanks_8        1  0.10987  0.10987  0.10987  pid_water
fairbanks_1        1  0.17360  0.17360  0.17360  fixed_setpoint

worst 5 scenarios (largest score):
  building_train_1/fairbanks_1     score  0.17360  return    -1499.9  best baseline fixed_setpoint
  building_train_8/fairbanks_8     score  0.10987  return     -949.2  best baseline pid_water
  building_train_8/atlanta_1       score  0.10843  return     -936.8  best baseline pid_water
  building_train_5/denver_3        score  0.10679  return     -922.7  best baseline pid_water
  building_train_1/phoenix_5       score  0.09106  return     -786.8  best baseline fixed_setpoint
```

## Siguiente paso

Siguiente paso: «M3 terminado, reanuda». Cerrará los resultados y el informe.
