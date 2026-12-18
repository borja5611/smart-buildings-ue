# 6. Conclusiones

> Versión larga de la sección 6 del informe. Las cifras salen de `results/metrics/informe_numeros.json`, que las reúne desde los resultados de los
> notebooks 07, 08 y 09.

## Qué ha funcionado

- **Predecir el cambio de temperatura de una zona.** El modelo final, un *gradient boosting* ajustado, falla 0,052 °C en el
  edificio de test, que no había intervenido en nada: 16 veces menos que suponer que nada cambia. Con edificio y clima nuevos
  a la vez falla 0,028 °C, 9 veces menos que la referencia.
- **Avisar de que una zona saldrá de su banda.** El clasificador alcanza un F1 de 0,976 en el edificio de test, frente a
  0,852 de la persistencia, y avisa del 0,986 de las salidas, también de las que la persistencia no
  puede ver.
- **Entender los datos antes de modelar.** El retardo del sensor, hallado en el análisis exploratorio, vale más que cambiar de algoritmo. Sin sus
  variables, el error de predicción se multiplica por 4,1; sin esa pieza, la puntuación de la política v2 sube de
  0,0079 a 0,0185.
- **Controlar con un modelo entrenado.** La política v2 baja la puntuación media de 0,0579 a 0,0077 frente a
  la mejor referencia del kit. Gana en los 30 escenarios del kit y en los 36 con edificios o climas nuevos.
- **Detectar zonas raras.** En las 9 zonas que el detector de anomalías marca, el error del modelo es 2,0 veces
  el de las normales. Dos de las cinco peores zonas del test son anómalas para ese detector.

## Qué no ha funcionado

- **La política v1** no mejora de forma concluyente a la mejor referencia: el intervalo de la diferencia incluye el cero.
- **La política v3** mejoraba un +2,4 % en el kit y un −0,1 % en los edificios nuevos, por debajo del 2 % fijado de
  antemano, y se descartó.
- **Agrupar las zonas** da grupos poco separados (silueta de 0,45), y usar el grupo como variable no mejora la predicción
  (+1,2 %).
- **Más filas** de los mismos edificios apenas cambian el error (−3,3 % al pasar de 300.000 a un millón).
- **Más edificios** no cambian el resultado en el edificio de test del kit (0,052 °C con y sin ellos). Sí ayudan en los edificios
  nuevos (−10 %).
- **Los cambios bruscos** siguen siendo difíciles: las filas con saltos de más de 5 °C son el 3,0 % y acumulan
  el 20 % del error.
- **El modelo de regresión memoriza parte del entrenamiento:** falla 2,1 veces más en un edificio que no ha visto que en los
  suyos. Por eso se informa siempre del error de validación y del de test.

## Limitaciones

- **Todo es simulado.** Los modelos y la política se han aprendido y medido con el mismo simulador, y los edificios nuevos salen del mismo generador.
  Nada garantiza el mismo resultado en un edificio real.
- **La firma térmica** exige simular el edificio apagado durante un mes. En un edificio real no se tendría, y por eso los modelos finales no la usan.
- **Muestras de filas.** Los modelos se han entrenado con muestras del dataset completo, no con todas sus filas.
- **Un solo año de clima,** y cada combinación de edificio y clima se observa en una sola época del año.
- **Frío extremo.** Con el clima de Fairbanks, la política v2 no llega a tiempo de calentar las zonas antes de que llegue la gente. Es su peor
  escenario (0,0481).
- **Fuera del kit la mejora es menor:** unas 9 veces sobre la referencia, frente a 16 en el
  edificio de test.

## Siguientes pasos

1. **Usar el clasificador como alarma temprana dentro de v2,** para adelantar el arranque solo en las zonas que se van a salir de la banda.
2. **Probar aprendizaje por refuerzo** (Q-learning o DQN) partiendo del modelo térmico, que permite entrenar sin simular cada paso.
3. **Antes de un edificio real:** vigilar la deriva de los datos y desplegar en sombra, con la mejor referencia del kit como respaldo.
4. **Simular más edificios y más de un año de clima,** que es lo que más limita lo que se puede afirmar.
