# EXP-003 · Política v3: cuándo arrancar y cuánto dejar enfriar

| Campo | Valor |
|---|---|
| Autor | Borja (P3) |
| Fecha | 16/12/2026 |
| Estado | terminado: **resultado negativo, se mantiene v2** |
| Versión del código | `8010f7a` (la que se midió en M9) |

## Hipótesis
Casi la mitad de la puntuación de v2 se acumula antes de las 9:00. Dos formas de gastar menos a esas horas:

- **H-A, arranque.** La regla de v2 arranca a destiempo algunas mañanas. Un modelo entrenado con resultados del simulador elegirá mejor la hora.
- **H-B, mínimo nocturno.** Mantener el edificio vacío a 285 K gasta más de lo que ahorra por la mañana. Un mínimo más bajo saldrá a cuenta.

## Cambio
v3 es v2 con dos piezas que se pueden activar por separado. Con las dos apagadas da exactamente las mismas acciones que v2.

| Pieza | Cómo funciona | Configuración medida |
|---|---|---|
| Arranque aprendido | A las 2:00 elige cuánto mover la hora de v2. Solo la mueve si la ganancia es segura y la mañana se parece a las de entrenamiento | Bosque aleatorio, 200 árboles, cuantil 0,2, *isolation forest* al 5 %, semilla 42 |
| Mínimo nocturno | Temperatura mínima sin gente | 279 K (v2 usa 285 K) |

## Técnicas y temario

| Paso | Técnica | Unidad |
|---|---|---|
| Techo de mejora en el gemelo | Programación dinámica con modelo conocido | U4 |
| Valor de cada hora de arranque | Montecarlo sobre un MDP de una decisión | U4 |
| Generalizar a otras mañanas | Q aproximada con regresión y *bagging*, y con bosque aleatorio; Q-Table como referencia | U2, U4 |
| Mañanas raras | *Isolation forest* y vuelta a la regla de v2 | U3, U6 |
| Elección de parámetros | Rejillas fijadas antes y validación cruzada por edificio | U5 |

## Escenarios y pasos

| Conjunto | Escenarios | Uso |
|---|---|---|
| Kit, sin el edificio de test | 25 | Elegir y validar por edificio |
| Edificios nuevos | 24 | Validación externa; no intervienen en ningún ajuste |
| Test | 17 | **No se ha usado**, porque v3 no se adopta |

1. Gemelo: 100 trabajos para saber cuánto se podía ganar (G1).
2. Simulador: 150 mañanas con 5 horas de arranque cada una, 750 retornos (S1).
3. Simulador: 97 episodios de 8640 pasos (M9).

## Referencia
v2 ([EXP-002](EXP-002_politica_v2.md)), en los mismos escenarios y con el mismo simulador.

## Resultado
Simulador, episodios completos. Mejora positiva es a favor de v3.

| | Nuevos (24) | Kit (25) |
|---|---|---|
| **v3 completa** | **−0,1 %**, sin efecto demostrable | +2,4 %, IC a favor |
| Solo el mínimo nocturno | −0,4 %, sin efecto demostrable | no medido |
| Solo el arranque | +0,1 %, sin efecto demostrable | no medido |

## Conclusión
**No se adopta.** Se pedía al menos un 2 % de mejora en los edificios nuevos.

- **H-A, se confirma a medias.** Hay mañanas mal arrancadas y el modelo acierta al elegir, pero el margen es pequeño: acertando siempre se ganaría un 1,7 % en ese tramo del día.
- **H-B, no se confirma en general.** Bajar el mínimo ahorra en algunos edificios y perjudica a los que ya no conseguían calentarse a tiempo.

**Idea para más adelante, sin probar:** bajar el mínimo nocturno solo en los edificios que demuestren recuperarse a tiempo. Habría que validarla con edificios que no se hayan usado aquí.

## Registro
[RESULTADOS](../docs/v3/RESULTADOS.md), [INFORME_V3](../docs/v3/INFORME_V3.md), `results/v3/` y los resúmenes de G1, S1 y M9 en `results/logs/`.
