<!-- Borrador P3. Resultados de las políticas de control; se condensa en la sección 5.4 del informe PDF. -->
# 5.4. Resultados de control

Todas las cifras son la puntuación media por paso en episodios de 30 días (8640 pasos), medida con el mismo simulador para todas las políticas.
**Menor es mejor.** Cada comparación es pareada: las dos políticas se miden en los mismos escenarios y el intervalo de confianza del 95 % de la
diferencia se calcula por *bootstrap*. La tabla sale de `results/metrics/control_resumen.csv`, que resume `comparacion_pareada.csv` (notebook 07).

| Escenarios | Comparación | Media | Media del rival | Diferencia | IC 95 % | Gana en |
|---|---|---|---|---|---|---|
| 30 del kit | v2 frente a `pid_water` | **0,00767** | 0,05787 | −0,05020 | de −0,06907 a −0,03578 | 30 de 30 |
| 30 del kit | v2 frente a v1 | **0,00767** | 0,05311 | −0,04544 | de −0,05685 a −0,03479 | 30 de 30 |
| 30 del kit | v1 frente a `pid_water` | 0,05311 | 0,05787 | −0,00476 | de −0,01897 a +0,00828 | 18 de 30 |
| 5 del edificio de test | v2 frente a `pid_water` | **0,00640** | 0,04289 | −0,03649 | de −0,04127 a −0,03171 | 5 de 5 |
| 5 del edificio de test | v1 frente a `pid_water` | 0,05832 | 0,04289 | +0,01543 | de +0,01193 a +0,01945 | 0 de 5 |
| 36 con edificio o clima nuevo | v2 frente a `pid_water` | **0,01087** | 0,05061 | −0,03974 | de −0,04732 a −0,03322 | 36 de 36 |
| 36 con edificio o clima nuevo | v2 frente a v1 | **0,01087** | 0,03841 | −0,02755 | de −0,03228 a −0,02419 | 36 de 36 |
| 36 con edificio o clima nuevo | v1 frente a `pid_water` | 0,03841 | 0,05061 | −0,01219 | de −0,01933 a −0,00580 | 21 de 36 |

**v2 reduce la puntuación media de 0,0579 a 0,0077 frente a la mejor referencia del kit, `pid_water`; la diferencia es de −0,0502, con un intervalo
del 95 % de −0,0691 a −0,0358.** Gana en los 30 escenarios. En los 36 con edificios o climas que no había visto, la reducción es de 0,0506 a 0,0109 y
también gana en todos.

![Puntuación media de cada política](../../results/figures/07_resumen.png)

![Una zona con v1 y con v2](../../results/figures/07_v1_v2_zona.png)

## Por qué gana v2

- **Cuenta con el retardo del sensor.** El sensor de cada zona da la temperatura del principio del paso. v2 estima la temperatura real antes de
  decidir. Sin esa pieza, su puntuación sube de 0,0079 a 0,0185 en los 25 escenarios del kit en que se repitió la prueba
  (`results/metrics/puntuaciones.csv`, variante `v2_sin_retardo`).
- **No oscila.** v1 enfría de más, recalienta de más y vuelve a empezar, porque no prevé el efecto de sus acciones. v2 prueba cada acción con su
  modelo térmico y elige la de menor coste. La segunda figura lo muestra en una zona.
- **Gasta cerca de un tercio.** En el kit, el coste de energía medio es de 0,0039 con v2, 0,0125 con `pid_water` y 0,0128 con v1: el 31 % y el 30 %.
  El malestar casi desaparece: 0,0002 frente a 0,0354 y 0,0286.

## Lo que no salió

- **v1 no es concluyente en el kit.** Su media es mejor que la de `pid_water` (0,0531 frente a 0,0579), pero el intervalo de la diferencia incluye
  el cero y en el edificio de test pierde en los cinco climas. En los escenarios nuevos sí gana (0,0384 frente a 0,0506).
- **v3 se descartó.** Mejoraba un 2,4 % en 25 escenarios del kit (de 0,00793 a 0,00773), pero un −0,1 % en 24 de edificios nuevos (de 0,01034 a
  0,01035). El mínimo exigido, fijado antes de simular, era un 2 % en los nuevos (`docs/v3/RESULTADOS.md`).

## Límites

- **Con frío extremo no llega a tiempo.** El peor escenario de v2 es `building_train_1` con el clima de Fairbanks (0,0481): parte de las zonas siguen
  frías cuando llega la gente. Arrancar antes no compensa, porque se gasta en calefacción lo que se gana en confort.
- **Todo es simulado.** El modelo térmico de v2 se aprendió con el mismo simulador con el que se mide. Los edificios nuevos salen del mismo generador,
  así que no demuestran que la política sirva en un edificio real.
