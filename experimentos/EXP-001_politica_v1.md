# EXP-001 · Política v1 por reglas

| Campo | Valor |
|---|---|
| Autor | Borja (P3) |
| Fecha | 15/12/2026 |
| Estado | en marcha: prueba corta hecha; falta M3 (30 escenarios completos) |
| Versión del código | `e57466e` |

## Hipótesis
Apagar los equipos cuando todas las zonas están en banda, y no dejar que el edificio se caliente de noche,
reduce el gasto y la penalización por confort frente a `pid_water`, la mejor baseline del kit.

## Cambio
Es la primera versión, así que no parte de un experimento anterior: sustituye la plantilla del kit, que
devuelve la acción cero. Reglas en [`docs/POLITICA_V1.md`](../docs/POLITICA_V1.md).

## Parámetros

| Parámetro | Valor |
|---|---|
| `ZONE_FULL_K` | 2 K |
| `AHU_FULL_K` | 2 K |
| `WATER_FULL_K` | 2 K |
| Banda nocturna | inferior: consigna de la zona; superior: el menor entre su consigna y el tope de confort |

## Escenarios y pasos
1. Prueba corta (M1): cuatro escenarios, 2016 pasos.
2. Evaluación completa (M3): los 30 escenarios, 8640 pasos.

## Referencia
`pid_water`. Puntuación con 8640 pasos: 0,05414 de media y 0,21168 en su peor escenario
(building_train_1/fairbanks_1).

## Resultado

### Prueba corta, 2016 pasos
Media de recompensa por paso; más cerca de 0 es mejor. Medido en el PC de Borja (M1).

| Escenario | `pid_water` | v1 | Mejora |
|---|---|---|---|
| building_train_8/phoenix_4 | −0,14179 | **−0,05846** | 59 % |
| building_train_1/fairbanks_1 | −0,37867 | **−0,24389** | 36 % |
| building_train_4/denver_2 | −0,04885 | **−0,03756** | 23 % |
| building_train_2/singapore_1 | **−0,02318** | −0,02358 | −2 % |

Diferencias con la máquina de referencia: en [`docs/DECISIONES.md`](../docs/DECISIONES.md).

### Evaluación completa, 8640 pasos
Pendiente de M3. No se puede deducir de la prueba corta.

## Conclusión
Provisional: la hipótesis se cumple en tres de los cuatro escenarios probados. En Singapur las dos políticas
quedan casi empatadas. Un día sin ocupación, v1 gasta más que
`pid_water`: conviene revisar la banda nocturna en fin de semana. La conclusión definitiva sale de M3.

## Registro
`results/metrics/short_compare.csv` (M1) y `results/metrics/runs.csv` (M3).
