# EXP-002 · Política v2 con un modelo entrenado

| Campo | Valor |
|---|---|
| Autor | Borja (P3) |
| Fecha | 15 y 16/12/2026 |
| Estado | terminado |
| Versión del código | `d62825b` |

## Hipótesis
v1 oscila porque no sabe cuánto va a cambiar la temperatura ni cuenta con que el sensor va un paso por detrás. Una política que lo prediga
con un modelo entrenado debería dejar de oscilar y bajar a la vez el malestar y el gasto.

## Cambio
Se sustituyen las reglas por un modelo térmico y una búsqueda de la acción más barata. **Son varios cambios a la vez**, así que el efecto de cada pieza
se mide aparte, quitándolas de una en una. Explicación en [una página](../docs/POLITICA_V2_RESUMEN.md).

## Escenarios y pasos
8640 pasos en todos los casos.
1. Los 30 escenarios del kit y los 36 con edificios o climas nuevos (bloque M5).
2. Cuatro variantes en los 25 escenarios de entrenamiento (bloque M6). El edificio de test no se usa para comparar variantes.

## Referencia
v1 ([EXP-001](EXP-001_politica_v1.md)) y `pid_water`, en los mismos escenarios y con el mismo simulador.

## Resultado
Menor es mejor. El intervalo es el de la diferencia con v2, al 95 %.

| Escenarios | v2 | v1 | `pid_water` | v2 gana en |
|---|---|---|---|---|
| 30 del kit | **0,0077** | 0,0531 (−0,057 a −0,035) | 0,0579 (−0,069 a −0,036) | 30 de 30 |
| Solo el edificio de test | **0,0064** | 0,0583 (−0,060 a −0,044) | 0,0429 (−0,041 a −0,032) | 5 de 5 |
| 36 nuevos | **0,0109** | 0,0384 (−0,032 a −0,024) | 0,0506 (−0,047 a −0,033) | 36 de 36 |

| Variante, 25 escenarios | Puntuación | Tiempo fuera de confort | Cambios bruscos |
|---|---|---|---|
| v2 completa | 0,0079 | 0,2 % | 0,5 % |
| Margen de 0,15 °C (v2 usa 0,3) | 0,0078 | 0,3 % | 0,5 % |
| Margen de 0,6 °C y menos frío de noche | 0,0083 | 0,2 % | 0,5 % |
| Sin el tamaño de cada zona | 0,0124 | 2,3 % | 1,9 % |
| Sin contar con el retardo | 0,0185 | 17,0 % | 0,5 % |
| v1 | 0,0521 | 33,5 % | 7,5 % |

## Conclusión
**Se confirma y se adopta v2.** Casi elimina el malestar y gasta cerca de un tercio que v1 y `pid_water`. Contar con el retardo es lo que más aporta al
confort; conocer el tamaño de cada zona, lo que evita los saltos.

La variante con 0,15 °C de margen es 0,0001 mejor. No se adopta: la diferencia no tiene efecto práctico y v2 es la que se ha medido en los 66 escenarios.

**Descartado en el gemelo:** arrancar antes cuando hace mucho frío. Reduce el malestar a un tercio, pero se gasta en calefacción lo que se gana: 0,0080
frente a 0,0078. El 97 % de la puntuación de v2 ya es gasto, así que una mejora tendría que venir de gastar menos.

## Registro
`results/metrics/puntuaciones.csv`, `comparacion_pareada.csv`, `oscilacion.csv`, `v2_confort_por_hora.csv` y `gemelo.csv`; notebook [07](../notebooks/07_politica_v2.ipynb).
