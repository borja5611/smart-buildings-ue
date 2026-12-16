# Cuánto se podría ganar, según el gemelo

Bloque G1, 25 escenarios de `D_kit`. **Todas las cifras son del gemelo**: sirven para decidir qué medir en el simulador, no como resultado. Menor puntuación es mejor.

| | Puntuación | Mejora frente a v2 |
|---|---|---|
| v2 | 0,00777 | — |
| Mejor hora de arranque cada día, conociendo el futuro | 0,00769 | **1,0 %** |
| Mínimo nocturno de 283 K | 0,00767 | 1,2 % |
| Mínimo nocturno de 281 K | 0,00761 | 2,0 % |
| Mínimo nocturno de 279 K | 0,00756 | **2,7 %** |

**Las dos palancas pasan la puerta**, pero con poco margen: el arranque pedía un 1 % y da un 1,05 %; el mínimo nocturno pedía un 2 % y da un 2,7 %. v2 está cerca de
lo mejor que se puede hacer moviendo solo estas dos cosas.

## Por ciudad

| Ciudad | Techo del arranque | Mínimo de 279 K |
|---|---|---|
| Denver | 3,4 % | 3,2 % |
| Atlanta | 1,6 % | 0,8 % |
| Fairbanks | 1,0 % | 5,0 % |
| Phoenix | 0,3 % | 0 % |
| Singapur | 0,3 % | 0 % |

Bajar el mínimo nocturno solo actúa donde hace frío de noche. En 17 de los 25 escenarios no cambia nada.

## Qué hora elige el oráculo

Desplazamiento respecto a la regla de v2, en pasos de 5 minutos, en 525 mañanas. Positivo es arrancar más tarde.

| k | −6 | 0 | 3 | 6 | 9 | 12 | 18 |
|---|---|---|---|---|---|---|---|
| Mañanas | 64 | 5 | 14 | 31 | 228 | 121 | 62 |

Casi siempre elige arrancar más tarde (87 % de las mañanas), y en el 12 %, más pronto. Los cuatro valores más elegidos, sin contar el 0, son los que se miden en el simulador: **−6, 9, 12 y 18**.

El techo se calcula día a día mirando hasta las 12:00, así que es aproximado: en tres escenarios de calor el resultado es incluso un poco peor que v2, porque a esa hora aún no se ha visto todo el
coste de arrancar tarde. Por eso las mediciones del simulador llegan hasta las 18:00.
