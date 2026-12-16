# El arranque como problema de decisión

Cada mañana laborable hay que elegir cuándo empezar a preparar el edificio. Se plantea como un MDP con **una sola decisión por episodio**.

| Elemento | En nuestro caso |
|---|---|
| **Estado** `s` | Lo que se sabe a las 2:00, cuatro horas antes de abrir |
| **Acción** `k` | Cuántos pasos de 5 minutos se retrasa el arranque respecto a la regla de v2. `k = 0` es v2 |
| **Retorno** `G(s, k)` | Suma de recompensas del simulador desde las 2:00 hasta las 18:00 |
| **Política** | La `k` con mayor ganancia segura; si no hay ninguna, `k = 0` |

## Estado

| Variable | Qué es |
|---|---|
| `D_calor`, `D_frio` | Grados que le faltan a la zona más fría y que le sobran a la más caliente para entrar en la banda, con el margen de v2 |
| `D_media` | Déficit medio, ponderado por superficie |
| `Text`, `dText` | Temperatura exterior y su cambio en las últimas 3 horas |
| `lunes` | 1 si el día anterior no fue laborable |
| `geom` | Media de `1000/superficie` de las zonas |
| `R_v2` | Antelación que daría la regla de v2 en ese momento |

Ninguna variable identifica el edificio ni la ciudad.

## De dónde sale el valor de cada acción

Es **Montecarlo**: se guarda el estado exacto del simulador a las 2:00, se ejecuta cada `k` desde ahí y se suma la recompensa real. Todas las `k` de una mañana
comparten los números aleatorios, así que la diferencia entre ellas se debe solo a la acción.

Como solo hay una decisión, la ecuación de Bellman se queda sin el valor del estado siguiente:

`Q(s, k) = E[ G | s, k ]`

El objetivo de Q-learning coincide entonces con el retorno, y aprender Q es un problema de **regresión**. Se aprende la ganancia frente a v2,
`G(s, k) − G(s, 0)`, porque es lo que decide.

Con tan pocas acciones y estados continuos, la Q-Table clásica obliga a trocear el estado. Se incluye como referencia y se compara con una regresión con *bagging* y un
bosque aleatorio, que generalizan entre mañanas parecidas.

## Por qué se detiene a las 18:00

Comprobado en el gemelo, en 5 escenarios y 30 mañanas. La fracción es cuánto de la diferencia entre acciones del día completo se ha visto ya a esa hora.

| Hasta | Fracción recogida | Sesgo |
|---|---|---|
| 12:00 | 70 % | Arrancar tarde parece hasta 1,7 veces mejor de lo que es (Singapur) |
| 15:00 | 89 % | 1,2 veces |
| **18:00** | **99 %** | Casi ninguno |

## Aproximaciones

- Las mañanas se muestrean sobre la trayectoria de v2. Con otra política, los estados cambiarían algo.
- Se ignora lo que el arranque de hoy influye en mañana.
- Son 6 mañanas por escenario, todas en la primera mitad del mes.
