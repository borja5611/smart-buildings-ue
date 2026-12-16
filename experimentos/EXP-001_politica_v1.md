# EXP-001 · Política v1 por reglas

| Campo | Valor |
|---|---|
| Autor | Borja (P3) |
| Fecha | 15/12/2026 |
| Estado | terminado |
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
`pid_water`, ejecutada con el mismo simulador: 0,0579 de media y 0,3018 en su peor escenario (building_train_1/fairbanks_1). El kit
publica 0,0541 y 0,2117, pero con una versión anterior del simulador.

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
El mismo simulador para las dos políticas (menor es mejor). El evaluador oficial (M3) da exactamente la misma cifra para v1 en los 30 escenarios.

| | v1 | `pid_water` |
|---|---|---|
| Media de 30 escenarios | **0,0531** | 0,0579 |
| Mediana | 0,0444 | **0,0354** |
| Peor escenario | **0,1736** | 0,3018 |

v1 gana en 18 de 30. Diferencia media de −0,0048, intervalo del 95 % de −0,019 a +0,008.

### Edificios y climas nuevos, 8640 pasos (M4)

| 36 escenarios | v1 | `pid_water` |
|---|---|---|
| Media | **0,0384** | 0,0506 |

v1 gana en 21 de 36. Diferencia media de −0,0122, intervalo del 95 % de −0,019 a −0,006.

## Conclusión
**La hipótesis se sostiene solo en parte.** En los 30 escenarios del kit la mejora no es concluyente: gana en climas extremos, pierde en
Atlanta y Denver por gasto y pierde en todo el edificio de test. En los edificios nuevos sí supera a `pid_water`. Su defecto principal es que oscila (notebook 06). Lo
corrige el [EXP-002](EXP-002_politica_v2.md).

## Registro
`results/metrics/short_compare.csv` (M1), `puntuaciones.csv` y `oscilacion.csv` (M2), y `results/metrics/runs.csv` (M3).
