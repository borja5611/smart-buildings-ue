# v3 frente a v2 en el simulador

**Decisión: no se adopta v3. La política de la entrega sigue siendo v2.**

v3 mejora en los edificios del kit, pero no en los edificios nuevos, que no habían intervenido en ningún ajuste. Los criterios se fijaron antes de simular.

Bloque M9: 97 episodios de 30 días. Todas las cifras son del simulador. Menor puntuación es mejor; mejora positiva es a favor de v3.

| Escenarios | v2 | v3 | Mejora | IC 95 % de la diferencia | Gana |
|---|---|---|---|---|---|
| 24 nuevos (validación externa) | 0,01034 | 0,01035 | **−0,1 %** | [−0,00013, +0,00017] | 15 de 24 |
| 25 del kit, con modelos que no han visto el edificio | 0,00793 | 0,00773 | **+2,4 %** | [−0,00037, −0,00006] | 20 de 25 |
| Los 49 juntos | 0,00911 | 0,00902 | +1,0 % | [−0,00021, +0,00002] | 35 de 49 |

## Criterios de adopción

| Criterio | Resultado | ¿Cumple? |
|---|---|---|
| Mejora de al menos el 2 % en los nuevos | −0,1 % | **No** |
| Mejora positiva en el kit | +2,4 % | Sí |
| Intervalo en los nuevos entero a favor de v3 | Incluye el 0 | **No** |
| Peor escenario, como mucho 1,05 veces el de v2 | 1,02 veces | Sí |
| Malestar en los nuevos, como mucho 2 veces el de v2 | 1,13 veces | Sí |
| Tiempo a más de 0,5 °C de la banda, como mucho 0,5 % | 1,26 % en los nuevos (v2, 1,16 %) | **No** |
| 99 % de las decisiones en 5 ms o menos | Cumple, con poco margen ([TIEMPOS](TIEMPOS.md)) | Sí |

## Qué aporta cada pieza

En los 24 escenarios nuevos:

| Variante | Mejora | IC 95 % de la diferencia | Mejora · igual · empeora |
|---|---|---|---|
| Solo el mínimo nocturno de 279 K | −0,4 % | [−0,00009, +0,00020] | 6 · 16 · 2 |
| Solo el arranque aprendido | +0,1 % | [−0,00006, +0,00003] | 14 · 2 · 8 |

Ninguna cumple los criterios por su cuenta.

## Por qué falla en los edificios nuevos

![Diferencia por escenario](../../results/figures/08_v3_por_escenario.png)

**Dos escenarios anulan lo que ganan los demás:**

| Escenario | Mejora | Ahorro en energía y emisiones | Malestar añadido | Tiempo a más de 0,5 °C con v2 |
|---|---|---|---|---|
| building_0509 / denver_1 | −5,3 % | 0,0008 | 0,0021 | 6,6 % |
| building_0522 / fairbanks_3 | −1,6 % | 0,0008 | 0,0015 | 12,2 % |

- Con v2, estos edificios **ya pasaban frío al abrir**. Si además se enfrían más de noche, no se recuperan a tiempo, y el malestar pesa más que el ahorro.
- No es solo el clima. Con el mismo denver_1, building_0512 mejora un 4,9 %; con el mismo fairbanks_3, building_0511 mejora un 5,1 %. La diferencia está en el edificio. Lo más probable es que le falte calefacción para su tamaño, pero no lo hemos comprobado por separado.
- Los cinco edificios del kit apenas muestran este caso (solo building_train_1/fairbanks_1, que también empeora). Por eso no se vio al elegir los 279 K.

**Sin esos dos escenarios, la mejora sería del 1,1 %**, todavía por debajo del 2 %. La decisión no depende de ellos.

## Por ciudad

| Ciudad | Nuevos | Kit |
|---|---|---|
| Atlanta | +0,3 % | +2,3 % |
| Denver | −0,1 % | +7,7 % |
| Fairbanks | 0,0 % | +2,8 % |
| Phoenix | +0,1 % | +0,7 % |
| Singapur | −0,5 % | 0,0 % |

## Desglose de la puntuación

| | Nuevos, v2 | Nuevos, v3 | Kit, v2 | Kit, v3 |
|---|---|---|---|---|
| Malestar | 0,00139 | 0,00157 | 0,00023 | 0,00026 |
| Energía | 0,00557 | 0,00552 | 0,00395 | 0,00388 |
| Emisiones | 0,00337 | 0,00326 | 0,00375 | 0,00359 |
| Horas climatizando entre las 2:00 y las 6:00 | 1,42 | 1,03 | 1,51 | 1,01 |

v3 hace lo que se buscaba, gastar menos antes de abrir, pero en los edificios nuevos lo paga en confort.

## Qué decidió el arranque aprendido

| | Nuevos | Kit |
|---|---|---|
| Mañanas decididas | 528 | 550 |
| Cambia la hora de v2 | 38 % | 39 % |
| Se queda en v2 porque la ganancia no es segura | 56 % | 49 % |
| Se queda en v2 porque la mañana es anómala | 6 % | 12 % |

Cuando cambia, casi siempre arranca 45 minutos más tarde (372 de 417 mañanas).

## Ficheros

`results/v3/comparacion_*.csv` y `.json`, y `results/v3/decisiones_D_v3.csv`. Se repiten con `scripts/v3_compare.py`.
