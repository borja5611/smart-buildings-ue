<!-- Borrador P1–P3. Sección 3 del informe PDF. [M3] = resultado pendiente de ese bloque. -->
# 3. Metodología

## 3.1. Entorno y reproducibilidad

El proyecto usa Python 3.12 y las versiones de librerías que fija el kit, registradas en `requirements.txt` y en
`results/env/`. El kit se mantiene en un commit concreto durante todo el trabajo. Toda la aleatoriedad parte de la
semilla 42.

El simulador usa un solo hilo, y evaluar una política en los 30 escenarios lleva horas. Las simulaciones se
dividen en trabajos independientes que se reparten entre varias terminales, empezando por los más largos. Cada
trabajo terminado queda registrado, de modo que una interrupción no obliga a repetir lo ya hecho.

La reproducibilidad se comprueba de dos formas: repitiendo el mismo episodio dos veces y comparándolo con los
valores publicados por el kit. Las diferencias de hasta 0,005 se atribuyen a la plataforma y se documentan; por
encima, se consideran un fallo. En la primera comprobación, el resultado de
referencia del kit se reprodujo con todas sus cifras y dos ejecuciones iguales dieron recompensas idénticas.
Con un episodio completo
de 30 días, dos ejecuciones volvieron a ser idénticas.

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

Con el dataset completo, las hipótesis 3 y 5 se cumplen: la respuesta al exterior varía entre un 32 % y un 65 % entre zonas del mismo
edificio, y en Phoenix v1 deja un 56 % de zonas fuera de banda, frente al 65 % de `pid_water`. Las otras tres no se sostienen. La
influencia del exterior es similar con los equipos en marcha, el recalentamiento no destaca en Fairbanks y la falta de confort
dura todo el día. Además, los cambios bruscos de temperatura los causan los propios equipos: el control oscila.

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

Resultados preliminares con siete días de simulación, como recompensa media por paso (más cerca de 0 es mejor):

| Escenario | `pid_water` | v1 |
|---|---|---|
| building_train_8, Phoenix | −0,1418 | **−0,0585** |
| building_train_1, Fairbanks | −0,3787 | **−0,2439** |
| building_train_4, Denver | −0,0488 | **−0,0376** |
| building_train_2, Singapur | **−0,0232** | −0,0236 |

v1 mejora a `pid_water` en tres de los cuatro escenarios y casi empata en el cuarto. Estas cifras **no son
comparables** con las de 30 días.

En los 30 escenarios con 30 días, v1 obtiene la mejor media: 0,0531 frente a 0,0579 de `pid_water` (menor es mejor). Gana en 18
escenarios, pero la diferencia no es concluyente: su intervalo del 95 % incluye el cero y depende sobre todo de un
escenario. Gana en los climas extremos y pierde en los templados, donde gasta más. **[M3: contraste con el evaluador oficial]**

Su limitación principal es que oscila: enfría de más, recalienta de más y vuelve a empezar, porque no prevé el efecto de sus
acciones. Predecir ese efecto es justo lo que aporta el modelo de regresión. También gasta energía también con el edificio vacío, que no aprovecha el aire exterior cuando está frío, que el recalentamiento es
todo o nada y que usa los mismos parámetros en todos los climas. Son los puntos de partida para mejorarla.

*Detalle: `docs/POLITICA_V1.md` y `notebooks/06_politica_v1.ipynb`.*
