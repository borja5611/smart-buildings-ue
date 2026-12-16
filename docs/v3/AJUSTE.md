# Elección del mínimo nocturno

**Hipótesis H-B:** mantener el edificio vacío a 285 K obliga a calentar aire exterior a la hora más fría. Un mínimo más bajo ahorra más de lo que cuesta recuperar la temperatura.

**Rejilla fijada antes de medir:** 279, 281, 283 y 285 K, con la regla de arranque de v2. 279 K (6 °C) es el límite que consideramos realista para no dañar el edificio; es un supuesto nuestro.

**Diagnóstico con v2 (simulador, 25 escenarios):** climatizar lejos de la hora de apertura supone de media un 3 % de la puntuación de cada escenario, y un 8 % en Fairbanks. Es todo lo que puede atacar esta palanca.

## Validación cruzada por edificio (gemelo)

En cada vuelta se elige el mínimo con cuatro edificios y se mide en el quinto.

| Edificio excluido | Mínimo elegido | Mejora en el excluido |
|---|---|---|
| building_train_1 | 279 K | 1,0 % |
| building_train_2 | 279 K | 5,2 % |
| building_train_4 | 279 K | 1,1 % |
| building_train_5 | 279 K | 0,0 % |
| building_train_8 | 279 K | 5,3 % |
| **Conjunto** | | **2,7 %** |

- La elección es estable: 279 K en las cinco vueltas.
- El malestar sube de 0,00023 a 0,00026, muy por debajo del límite de 2 veces.
- Pasa el requisito del 2 %, así que **279 K se prueba en el simulador (M9)**. No se adopta todavía.

**Cuidado:** es el valor más bajo de la rejilla, así que quizá uno menor puntuase mejor. No se prueba, porque el límite se fijó por realismo, no por la puntuación.

# Elección del arranque aprendido

**Hipótesis H-A:** la regla de v2 arranca a destiempo algunas mañanas, y la hora mejor depende del estado de esa mañana.

## Techo real (simulador, bloque S1)

150 mañanas de 25 escenarios, con 5 horas de arranque cada una. Los porcentajes son sobre el coste de v2 entre las 2:00 y las 18:00.

| | Mejora |
|---|---|
| **Acertar siempre la mejor hora (techo)** | **1,71 %**, IC 95 % [1,19, 2,38] |
| El mismo techo en el gemelo | 1,23 % |
| Arrancar siempre 30 min antes | −0,6 % |
| Arrancar siempre 45 min después | +0,5 % |
| Arrancar siempre 60 min después | −1,7 % |
| Arrancar siempre 90 min después | −7,7 % |

Supera el mínimo fijado del 1,5 %, así que se sigue. El margen está en Denver (5,3 %) y Atlanta (2,6 %); en Singapur casi no hay (0,3 %).

## Comparación de modelos

Validación cruzada dejando fuera un edificio. La mejora es exacta, porque S1 midió todas las opciones de cada mañana. Media de los 5 edificios e IC del conjunto:

| Modelo | Cuantil | Mejora | IC 95 % | Mañanas que se quedan en v2 |
|---|---|---|---|---|
| Q-Table por tramos | — | 0,88 % ± 0,84 | [0,27, 1,14] | 59 % |
| Regresión con *bagging* | 0,5 | 0,62 % ± 1,01 | [−0,24, 1,08] | 19 % |
| | 0,2 | 0,77 % ± 1,02 | [0,11, 0,95] | 63 % |
| | 0,1 | 0,53 % ± 0,81 | [0,06, 0,71] | 79 % |
| Bosque aleatorio | 0,5 | 0,96 % ± 1,37 | [−0,12, 1,32] | 23 % |
| | **0,2** | **1,23 % ± 1,08** | **[0,43, 1,35]** | 57 % |
| | 0,1 | 0,97 % ± 0,89 | [0,31, 1,07] | 69 % |

**Elegido: bosque aleatorio con cuantil 0,2.** Cumple los cuatro requisitos: techo suficiente, intervalo por encima de 0, malestar dentro del límite y 11 % de mañanas anómalas (máximo, 50 %). Empeora a v2 en el 4 % de las mañanas.

**Cautelas:**

- La cifra del elegido es algo optimista, porque se eligió el mejor de nueve. Las diferencias entre modelos caben dentro del ruido.
- Ser conservador ayuda: con el cuantil 0,5, ni el bosque ni la regresión descartan una mejora nula.
- Ponderando por coste, la mejora es del 0,87 %: **el arranque solo difícilmente llegará al 2 % exigido**. Tiene que sumarse al mínimo nocturno.
- En los climas más fríos casi todas las mañanas se marcan como anómalas si el modelo no ha visto ese edificio, y se queda en v2.
