<!-- Borrador P1–P3. Sección 3 del informe PDF. -->
# 3. Metodología

## 3.1. Entorno y reproducibilidad

El proyecto usa Python 3.12 y las versiones de librerías que fija el kit, registradas en `requirements.txt` y en
`results/env/`. El kit se mantiene en un commit concreto durante todo el trabajo. Toda la aleatoriedad parte de la
semilla 42.

El simulador usa un solo hilo, y evaluar una política en los 30 escenarios lleva horas. Las simulaciones se
dividen en trabajos independientes que se reparten entre varias terminales, empezando por los más largos. Cada
trabajo terminado queda registrado, de modo que una interrupción no obliga a repetir lo ya hecho.

La reproducibilidad se comprueba de dos formas. Repetir un episodio de 30 días da recompensas idénticas. Y con la versión del kit con la que
sus autores publicaron los resultados se reproducen los 20 comprobados.

## 3.2. Análisis exploratorio

El análisis (`notebooks/04_eda.ipynb`) estudia las distribuciones por clima y por política, las correlaciones con
el objetivo, los valores extremos, el reparto de la penalización entre confort, energía y emisiones, y el
desequilibrio de la variable de clasificación. Se usa la correlación de Spearman porque no exige que las
relaciones sean lineales.

Se contrastan cinco hipótesis, que deciden qué variables y modelos tienen sentido:

1. La temperatura exterior influye más en una zona cuando su climatizadora está apagada.
2. El recalentamiento es lo que más mueve la temperatura en el clima frío de Fairbanks.
3. Las zonas de un mismo edificio responden de forma distinta al exterior, lo que justifica agruparlas.
4. Los problemas de confort se concentran en las primeras horas de ocupación.
5. La política v1 deja menos zonas fuera de banda que `pid_water` en climas calurosos.

El hallazgo más útil fue un **retardo de medida**: el sensor de cada zona da la temperatura del principio del paso, así que el efecto de una orden
se ve en la fila siguiente. Teniéndolo en cuenta:

- **Se sostienen la 2, la 3 y la 5.** En Fairbanks, el recalentamiento mueve 1,77 °C por paso y el aire impulsado, 1,49. La respuesta al exterior
  varía entre un 32 % y un 65 % entre zonas del mismo edificio. En Phoenix, v1 deja un 56 % de zonas fuera de banda, frente al 65 % de `pid_water`.
- **La 1 sale al revés.** El exterior influye más con la climatizadora en marcha, porque al menos el 30 % del aire que impulsa viene de fuera.
- **La 4 depende del control.** Los controladores del dataset oscilan y fallan todo el día. Con v2, que no oscila, el poco malestar que
  queda sí se concentra en las primeras horas.

Los cambios bruscos de temperatura los causan los propios equipos, no son errores de medida.

## 3.3. Preprocesamiento

| Decisión | Justificación |
|---|---|
| No imputar valores nulos | Solo falta el objetivo de clasificación en la última hora de cada episodio; esas filas se excluyen |
| Mantener los valores extremos | Son comportamiento físico del edificio, no errores de medida |
| Pasar las temperaturas a °C y las posiciones a fracciones | Facilita la lectura y no afecta a los modelos |
| Representar hora y día con seno y coseno | Las 23 h y las 0 h deben quedar próximas |
| Añadir la temperatura de 5 y 15 minutos antes | Recoge la inercia de la zona |
| Escalar las variables continuas dentro del *pipeline* | Lo necesitan los modelos lineales, KNN y las redes; se ajusta solo con entrenamiento |
| Excluir los campos con escala desconocida | No se usa lo que no se puede interpretar |

El resultado son 30 variables de entrada: 25 continuas y 5 binarias. De forma opcional se añaden las tres de la
firma térmica. Para entrenar con rapidez se prepara una muestra de un millón de filas que conserva la proporción
de cada edificio y política.

## 3.4. Política v1: un controlador por reglas

Antes de entrenar ningún modelo se construyó un controlador comprensible, que sirve de referencia y de fuente de
datos. Sigue cuatro ideas:

1. **Elegir la banda.** En horario de confort, y durante la hora anterior, todas las zonas deben estar en la
   banda de confort. El resto del tiempo se deja enfriar el edificio, pero no que supere el límite superior de
   confort, porque recuperar un edificio caliente por la mañana es caro.
2. **Actuar en proporción al error.** Cada zona abre su compuerta según lo lejos que esté de la banda, con el
   máximo a 2 °C. El recalentamiento se activa solo si la zona está fría.
3. **Coordinar los equipos comunes.** Cada climatizadora ajusta su esfuerzo a la media de los errores de sus
   zonas, y el agua caliente, a la zona que más calor necesita.
4. **No gastar sin motivo.** Si todas las zonas están en banda, los equipos se apagan.

La relación entre zonas y equipos se lee de la ficha de cada edificio, así que las mismas reglas sirven para
cualquier tamaño.

En los 30 escenarios con 30 días, v1 obtiene la mejor media: 0,0531 frente a 0,0579 de `pid_water` (menor es mejor). Gana en 18
escenarios, pero la diferencia no es concluyente: su intervalo del 95 % incluye el cero y depende sobre todo de un
escenario. Gana en los climas extremos y pierde en los templados, donde gasta más. El evaluador oficial del kit da exactamente la misma
puntuación.

Su limitación principal es que oscila: enfría de más, recalienta de más y vuelve a empezar, porque no prevé el efecto de sus
acciones. También gasta energía con el edificio vacío y usa los mismos parámetros en todas las zonas.

*Detalle: `docs/POLITICA_V1.md` y `notebooks/06_politica_v1.ipynb`.*

## 3.5. Política v2: decidir con un modelo entrenado

La política v2 corrige esos defectos con un modelo de la temperatura de cada zona.

**El modelo.** Una ecuación de siete coeficientes da la temperatura de la zona dentro de cinco minutos, a partir del aire que recibe, la inercia y el
exterior. En un edificio nuevo no se conocen los coeficientes, así que una regresión lineal los predice con la superficie y la fachada de la zona. Se
compararon cuatro modelos con validación cruzada, dejando fuera un edificio cada vez:

| Modelo | Error medio a 5 minutos |
|---|---|
| Suponer que la temperatura no cambia | 0,496 °C |
| La misma ecuación para todas las zonas | 0,165 °C |
| **Regresión lineal** | **0,048 °C** |
| Ridge | 0,048 °C |
| Bosque aleatorio | 0,044 °C |

Se eligió la regresión lineal: el bosque mejora solo cuatro milésimas y es mucho menos interpretable. En el edificio de test, el error es
también de 0,048 °C.

**La decisión.** En cada paso, v2 estima la temperatura real contando con el retardo del sensor, prueba 225 combinaciones por climatizadora y aplica la de
menor coste, con los mismos pesos que la puntuación. Sin gente en el edificio, solo actúa si la temperatura es extrema.

**El resultado.**

| Escenarios | v2 | v1 | `pid_water` | v2 gana en |
|---|---|---|---|---|
| 30 del kit | **0,0077** | 0,0531 | 0,0579 | 30 de 30 |
| Solo el edificio de test | **0,0064** | 0,0583 | 0,0429 | 5 de 5 |
| 36 con edificios o climas nuevos | **0,0109** | 0,0384 | 0,0506 | 36 de 36 |

Ningún intervalo de confianza de la diferencia contiene el cero. v2 mejora a la vez el confort y el gasto: las zonas pasan fuera de la banda de
confort el 0,2 % del tiempo, frente al 34 % de v1, con cerca de un tercio de la energía y las emisiones.

**Qué aporta cada pieza.** Se repitieron 25 escenarios quitando una cada vez. Sin contar con el retardo, la puntuación sube de 0,0079 a 0,0185. Sin el
tamaño de cada zona, a 0,0124 y con cuatro veces más cambios bruscos.

**Límites.** El modelo se ha aprendido del mismo simulador con el que se mide. Con frío extremo no llega a tiempo: en los tres casos con más malestar, entre el 19 % y
el 40 % de las zonas siguen frías al abrir. Arrancar antes no compensa, según una estimación sin simular, porque se gasta en calefacción lo que se gana en confort.

*Figuras propuestas: `results/figures/07_resumen.png`, `07_edificios.png` y `07_v1_v2_zona.png`. Detalle: `notebooks/07_politica_v2.ipynb`.*

## 3.6. Política v3: una mejora que no se mantuvo

Casi la mitad de la puntuación de v2 se acumula antes de las 9:00. v3 intenta gastar menos a esas horas con dos cambios: un modelo que aprende a qué hora arrancar
cada mañana y un mínimo nocturno de 279 K en lugar de 285.

La hora de arranque se planteó como una decisión diaria. El valor de cada opción se midió en el simulador con Montecarlo, en 150 mañanas, y se generalizó con un bosque aleatorio,
elegido entre nueve configuraciones con validación cruzada por edificio.

| Escenarios | v2 | v3 | Mejora | IC 95 % de la diferencia |
|---|---|---|---|---|
| 25 del kit, sin haber visto el edificio | 0,00793 | 0,00773 | 2,4 % | de −0,00037 a −0,00006 |
| 24 de edificios nuevos | 0,01034 | 0,01035 | −0,1 % | de −0,00013 a +0,00017 |

**No se adoptó.** Se había fijado de antemano una mejora mínima del 2 % en los edificios nuevos. Dos de ellos, que ya pasaban frío al abrir, empeoran lo suficiente para anular
el ahorro de los demás. El test no se utilizó.

*Figura propuesta: `results/figures/08_v3_por_escenario.png`. Detalle: `docs/v3/INFORME_V3.md`.*

## 3.7. Comprobaciones de v2

El evaluador oficial del kit da a v2 exactamente la misma puntuación que el programa propio, en los 30 escenarios. Con la versión anterior del simulador, v2 obtiene 0,0078 y
también gana en todos a v1 (0,0489) y a `pid_water` (0,0541).
