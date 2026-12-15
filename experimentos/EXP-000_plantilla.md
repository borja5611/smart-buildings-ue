# EXP-NNN · Título corto

> Copia este fichero como `EXP-NNN_nombre.md`. **Un solo cambio por experimento**: si cambias dos cosas, no
> sabrás cuál ha tenido efecto.

| Campo | Valor |
|---|---|
| Autor | |
| Fecha | dd/mm/aaaa |
| Estado | planificado / en marcha / terminado |
| Versión del código | commit corto |

## Hipótesis
Qué crees que va a pasar y por qué.

## Cambio único
Qué cambia respecto a la referencia.

## Parámetros

| Parámetro | Referencia | Este experimento |
|---|---|---|
| | | |

## Escenarios y pasos
Edificios, climas y número de pasos. Para comparar con las baselines: los 30 escenarios con 8640 pasos. No uses
`building_train_7` para decidir nada.

## Referencia
Con qué se compara (por ejemplo, EXP-001), en los mismos escenarios y pasos.

## Resultado

| Métrica | Referencia | Este experimento | Diferencia |
|---|---|---|---|
| Puntuación media (menor es mejor) | | | |
| Peor escenario | | | |

## Conclusión
¿Se confirma la hipótesis? ¿Se adopta el cambio?

## Registro
Filas en [`results/metrics/runs.csv`](../results/metrics/runs.csv): commit, política y fecha.
