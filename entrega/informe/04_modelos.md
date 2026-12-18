# 4. Modelos utilizados y justificación

> Versión larga de la sección 4 del informe. Todo sale del [notebook 08](../../notebooks/08_modelos.ipynb); las cifras están en
> `results/metrics/08_*` y se copian aquí desde `results/metrics/informe_numeros.json`.

## 4.1 Qué se predice y con qué se compara

Los modelos predicen dos cosas de cada zona:

| Objetivo | Tipo | Pregunta | Referencia sencilla |
|---|---|---|---|
| `dT_next` | Regresión | ¿Cuántos grados cambia la zona en los cinco minutos siguientes? | Suponer que no cambia |
| `out_of_band_next_1h` | Clasificación | ¿Saldrá de su banda de confort durante la hora siguiente? | Persistencia: seguirá como está |

Un modelo que no supere a su referencia no ha aprendido nada útil. La persistencia es exigente: acierta el 86 % de las veces,
porque la mayoría de las zonas que están fuera de la banda siguen fuera una hora después.

Los datos son los de desarrollo: 300.000 filas de los cinco edificios del kit, con 34 variables. Ninguna variable
dice qué edificio, qué ciudad o qué política es. La validación deja **un edificio fuera cada vez** (cinco pliegues), y el escalado se ajusta dentro de
cada pliegue. El edificio de test no interviene en nada de esta sección.

## 4.2 Cinco modelos por objetivo

| Modelo | Por qué puede encajar | Desventaja |
|---|---|---|
| **Lineal** (Ridge en regresión, logística en clasificación) | Si la física es casi lineal, basta, y se entiende coeficiente a coeficiente | No recoge umbrales ni efectos combinados: la compuerta solo importa si la climatizadora está en marcha |
| **Árbol de decisión** | Aprende reglas con umbrales, como las de un controlador, y se puede leer | Predice a escalones y es inestable |
| **Bosque aleatorio** (*bagging*) | Promedia muchos árboles y corrige esa inestabilidad | Ocupa mucho y tiende a memorizar el entrenamiento |
| ***Gradient boosting*** por histogramas | Cada árbol corrige el error de los anteriores; suele ser el más preciso con datos en tabla | Tiene más hiperparámetros y sobreajusta si no se detiene a tiempo |
| **Red neuronal** (dos capas, 64 y 32 neuronas) | Aproxima relaciones suaves y no lineales | Necesita escalado y es la más difícil de interpretar |

Los cinco se miden en igualdad de condiciones: mismos pliegues, mismas variables y mismas métricas.

## 4.3 Resultados de la validación

Media ± desviación entre los cinco edificios (`08_cv_regresion.csv` y `08_cv_clasificacion.csv`).

| Modelo de regresión | MAE (°C) | MAE en entrenamiento | RMSE (°C) | R² |
|---|---|---|---|---|
| Referencia: nada cambia | 0,742 ± 0,173 | — | 2,033 | 0,000 |
| Lineal | 0,122 ± 0,022 | 0,113 | 0,245 | 0,985 |
| Árbol de decisión | 0,127 ± 0,027 | 0,114 | 0,259 | 0,983 |
| Bosque aleatorio | 0,042 ± 0,012 | 0,021 | 0,114 | 0,997 |
| *Gradient boosting* | 0,058 ± 0,014 | 0,050 | 0,138 | 0,995 |
| Red neuronal | 0,038 ± 0,006 | 0,033 | 0,078 | 0,999 |
| ***Gradient boosting* ajustado** | 0,041 ± 0,010 | 0,020 | 0,109 | 0,997 |

| Modelo de clasificación | Exactitud | Precisión | *Recall* | F1 | Área ROC |
|---|---|---|---|---|---|
| Referencia: siempre sí | 0,554 | 0,554 | 1,000 | 0,711 | 0,500 |
| Referencia: persistencia | 0,860 | 0,993 | 0,755 | 0,858 | 0,874 |
| Lineal (logística) | 0,795 | 0,855 | 0,762 | 0,804 | 0,863 |
| Árbol de decisión | 0,968 | 0,980 | 0,962 | 0,971 | 0,986 |
| Bosque aleatorio | 0,977 | 0,981 | 0,977 | 0,979 | 0,997 |
| *Gradient boosting* | 0,975 | 0,982 | 0,973 | 0,978 | 0,997 |
| Red neuronal | 0,972 | 0,977 | 0,973 | 0,975 | 0,996 |
| ***Gradient boosting* ajustado** | 0,978 | 0,983 | 0,977 | 0,980 | 0,997 |

![Validación por edificio de los modelos de regresión y de clasificación](../../results/figures/08_modelos_comparacion.png)

Tres lecturas:

- **En regresión, todos mejoran con mucho a la referencia**, pero el lineal y el árbol se quedan lejos de los demás: la respuesta de una zona depende
  de combinaciones de variables que ninguno de los dos representa bien. La menor media es la de la red neuronal
  (0,038 °C), que además es la que menos varía entre edificios.
- **En clasificación, el modelo lineal acierta menos que la persistencia** (F1 de 0,804 frente a 0,858): que una zona
  se salga depende de umbrales, como la banda o la climatizadora en marcha o parada, y un modelo lineal no los representa.
- **Los demás clasificadores quedan casi empatados**, con áreas ROC entre 0,986 y 0,997.

La figura `08_modelos_por_edificio.png` muestra el error en cada edificio dejado fuera. Los tres mejores modelos (bosque, *gradient boosting* ajustado
y red neuronal) son los mismos en 5 de los 5 edificios: la comparación no depende de uno en concreto.

## 4.4 Optimización de hiperparámetros

Se ajustan dos modelos, cada uno con un método de búsqueda, siempre validando por edificio:

- **Lineal, búsqueda en rejilla** de la regularización. El error apenas cambia en toda la rejilla (de 0,1219 a
  0,1223 °C): su límite no es el ajuste, sino que la relación no es lineal.
- ***Gradient boosting*, búsqueda aleatoria** de 30 combinaciones en regresión y 20 en clasificación, sobre una
  rejilla fijada de antemano, con parada temprana (`08_hpo_regresion.csv` y `08_hpo_clasificacion.csv`).

| Hiperparámetro | Regresión | Clasificación |
|---|---|---|
| Hojas por árbol (`max_leaf_nodes`) | 255 | 255 |
| Tasa de aprendizaje (`learning_rate`) | 0,1 | 0,03 |
| Árboles como máximo (`max_iter`) | 300 | 600 |
| Filas mínimas por hoja (`min_samples_leaf`) | 20 | 100 |
| Regularización L2 (`l2_regularization`) | 0 | 0 |

En regresión, el ajuste baja el error un 28 %: de 0,058 a 0,041 °C. En clasificación quedaba poco
margen: el área ROC pasa de 0,997 a 0,997.

**Validación cruzada anidada.** Elegir hiperparámetros mirando la validación puede dar un resultado optimista. Para medirlo, la búsqueda se repite
entera dentro de cada pliegue, de modo que el edificio que queda fuera no interviene ni en el entrenamiento ni en la elección (`08_cv_anidada.csv`; con
la mitad de los episodios de cada edificio, para acortar). El error en esos edificios es de 0,0475 °C, frente a 0,0474 °C con los
hiperparámetros elegidos, en los mismos pliegues y con los mismos datos (+0,3 %). La diferencia es pequeña: elegir los hiperparámetros mirando la validación no ha inflado el resultado.

## 4.5 Sobreajuste

Se mira de dos formas (`08_sobreajuste.csv` y `08_curva_validacion.csv`):

- **Entrenamiento frente a validación.** El bosque falla 2,0 veces más en un edificio nuevo que en los suyos, y el
  *gradient boosting* ajustado, 2,1 veces. Los dos memorizan parte del entrenamiento. Eso no los invalida, porque lo que se
  informa es el error de validación, pero avisa de que su ventaja se puede reducir con edificios distintos. El lineal casi no tiene distancia
  (1,1), pero tampoco llega; la red neuronal tiene 1,1.
- **Curva de validación.** Al pasar de 7 a 255 hojas por árbol, el error de validación baja de
  0,065 a 0,041 °C y el de entrenamiento, de 0,058 a 0,020 °C. La
  validación mejora cada vez menos: de 127 a 255 hojas baja un 2,9 %, menos que la
  desviación entre edificios, mientras el entrenamiento baja un 23 %. El valor elegido está en el borde de la rejilla,
  pero ampliarla solo aumentaría la distancia entre los dos errores.

![Sobreajuste: curva de validación y error de entrenamiento y de validación de cada modelo](../../results/figures/08_modelos_sobreajuste.png)

## 4.6 Tres experimentos

1. **¿Importa el retardo del sensor?** El análisis exploratorio descubrió que el sensor de cada zona va un paso por detrás: lo que se mide ahora es el
   efecto de la orden anterior. Por eso los datos llevan cuatro variables con el aire enviado en los pasos anteriores. Sin ellas, el modelo lineal
   falla 4,0 veces más (0,483 frente a 0,122 °C) y el *gradient boosting* ajustado,
   4,1 veces más (0,168 frente a 0,041 °C). Ningún algoritmo recupera una información que no está en sus
   variables (`08_retardo.csv`).
2. **¿Vale para edificios que no ha visto?** Entrenado con los cinco edificios del kit y medido en los seis nuevos de desarrollo, falla
   0,025 °C, 11 veces menos que la referencia (0,268 °C). El clasificador alcanza un área ROC de
   0,998 y un F1 de 0,979, frente a 0,868 de la persistencia (`08_edificios_nuevos.csv`). En esos
   edificios la temperatura cambia menos, así que su error no se puede comparar con el de la validación: lo comparable es la mejora sobre la referencia.
3. **¿Mejoraría con más datos?** Con un millón de filas de los mismos edificios en lugar de 300.000, el error en edificios nuevos pasa de
   0,0252 a 0,0243 °C (−3,3 %). No llega al 5 % que habíamos fijado para usar las muestras ampliadas: lo que
   falta no son filas, sino variedad de edificios (`08_curva_aprendizaje.csv`).

![Efecto de quitar las variables del aire de los pasos anteriores](../../results/figures/08_modelos_retardo.png)

## 4.7 Variables que más pesan

La importancia por permutación mide cuánto empeora el modelo al desordenar una variable, en un edificio que no ha visto (`08_importancia.csv`). Las
tres primeras son:

1. efecto esperado del aire del paso anterior;
2. efecto esperado del aire de dos pasos antes;
3. cambio de temperatura en el paso anterior.

Reúnen el 93 % de la suma de importancias. Tiene sentido físico: mandan el aire enviado en los pasos anteriores y la inercia de la zona,
que es lo que el retardo del sensor hacía esperar. Las variables de calendario y de ocupación apenas cuentan para un horizonte de cinco minutos.

![Las diez variables que más pesan en el modelo de regresión](../../results/figures/08_modelos_importancia.png)

## 4.8 Elección final

La regla se escribió antes de aplicarla:

1. Gana el modelo de mejor media en la validación por edificio.
2. Si otro más sencillo queda a menos de una desviación entre edificios, o de un 5 %, gana el sencillo. El orden de sencillez es: lineal, árbol,
   *gradient boosting*, bosque y red neuronal.
3. La regla se aplica al error: el MAE en regresión y, en clasificación, 1 − área ROC.

Con ella, el modelo final de los dos objetivos es el **gradient boosting ajustado**. En regresión queda a 0,0035 °C de la
red neuronal, dentro de su desviación entre edificios (0,0058 °C), y la regla lo prefiere por ser más sencillo. En
clasificación tiene la mejor media.

- **Datos de entrenamiento.** Los modelos finales se entrenan con todos los datos de desarrollo: los cinco edificios del kit y los seis nuevos
  (500.000 filas, con las muestras normales). Se guardan también dos modelos **secundarios**, entrenados solo con los cinco del kit: no
  deciden nada y sirven para medir, en la evaluación, cuánto aporta ver más edificios.
- **Umbral del clasificador.** No avisar de una zona que se va a salir es peor que avisar de más. Por eso el umbral es el que maximiza F2, que da al
  *recall* el doble de peso, calculado con predicciones hechas fuera de pliegue: 0,17. Con él, el *recall* es de 0,987
  y la precisión, de 0,961; con 0,50 serían 0,976 y 0,983 (`08_umbral.csv`).
- **Tamaño.** Los modelos ocupan 3,6 y 6,9 MB y están en `models/`, descritos en
  `models/p4_modelos.json`.

## Ficheros

| Qué | Dónde |
|---|---|
| Notebook | `notebooks/08_modelos.ipynb` |
| Código común | `src/sbue/modelos.py` y sus pruebas, `tests/test_modelos.py` |
| Resultados | `results/metrics/08_*` |
| Figuras | `results/figures/08_modelos_*.png` |
| Modelos | `models/p4_regresion.joblib`, `p4_clasificacion.joblib` y los dos secundarios, `p4_*_kit.joblib` |
| Ficha del experimento | `experimentos/EXP-004_modelos_p4.md` |
