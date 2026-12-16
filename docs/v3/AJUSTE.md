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
