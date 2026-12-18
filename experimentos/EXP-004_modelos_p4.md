# EXP-004 · Modelos de predicción: comparación, ajuste y elección

| Campo | Valor |
|---|---|
| Autor | Borja |
| Fecha | 18/12/2026 |
| Estado | terminado |
| Versión del código | `ac1667d` y el commit de esta ficha |

## Hipótesis
Con las variables del aire enviado en los pasos anteriores (D33), un modelo no lineal predice el cambio de temperatura de una zona en cinco minutos
con un error muy inferior al de suponer que nada cambia, y avisa mejor que la persistencia de que una zona saldrá de su banda en la hora siguiente.
También en edificios que no ha visto.

## Cambio único
No es una variante de una política, sino la comparación de cinco modelos por objetivo en igualdad de condiciones: mismas variables
(`construir_features`, 34), mismos pliegues (un edificio fuera cada vez) y mismas métricas. Notebook: [08](../notebooks/08_modelos.ipynb).

## Parámetros

| Parámetro | Valor |
|---|---|
| Datos | `data/sample/p4_trainval.parquet`: 300.000 filas, 5 edificios, 8 políticas |
| Validación | `GroupKFold` con un edificio fuera cada vez; escalado dentro del `Pipeline` |
| Semilla | 42 |
| Búsqueda | Rejilla para el lineal; aleatoria para el *gradient boosting*: 30 intentos en regresión y 20 en clasificación |
| Elegidos, regresión | `min_samples_leaf` = 20, `max_leaf_nodes` = 255, `max_iter` = 300, `learning_rate` = 0.1, `l2_regularization` = 0 |
| Elegidos, clasificación | `min_samples_leaf` = 100, `max_leaf_nodes` = 255, `max_iter` = 600, `learning_rate` = 0.03, `l2_regularization` = 0 |
| Regla de elección | Mejor media; si otro más sencillo queda a menos de una desviación entre edificios o de un 5 %, gana el sencillo. Escrita antes de aplicarla |

## Escenarios y pasos
No se simula nada: se usan las muestras ya generadas. `building_train_7` y los ficheros de test no intervienen (lo comprueba
`tests/test_planb_datos.py`).

## Referencia
Regresión: suponer que la temperatura no cambia. Clasificación: persistencia (la zona sigue como está) y «siempre sí».

## Resultado

Validación por edificio (media ± desviación entre los cinco). Detalle en `results/metrics/08_cv_regresion.csv` y `08_cv_clasificacion.csv`.

| Modelo | MAE (°C) | MAE entrenamiento | R² | F1 | Área ROC | Área ROC entrenamiento |
|---|---|---|---|---|---|---|
| Referencia | 0,742 ± 0,173 | — | 0,000 | 0,858 | 0,874 | — |
| Lineal (Ridge / logística) | 0,122 ± 0,022 | 0,113 | 0,985 | 0,804 | 0,863 | 0,8773 |
| Árbol de decisión | 0,127 ± 0,027 | 0,114 | 0,983 | 0,971 | 0,986 | 0,9877 |
| Bosque aleatorio | 0,042 ± 0,012 | 0,021 | 0,997 | 0,979 | 0,997 | 0,9996 |
| *Gradient boosting* | 0,058 ± 0,014 | 0,050 | 0,995 | 0,978 | 0,997 | 0,9976 |
| Red neuronal | 0,038 ± 0,006 | 0,033 | 0,999 | 0,975 | 0,996 | 0,9969 |
| *Gradient boosting* ajustado | 0,041 ± 0,010 | 0,020 | 0,997 | 0,980 | 0,997 | 0,9997 |

| Experimento | Resultado | Fichero |
|---|---|---|
| Validación anidada | 0,0475 °C en el edificio exterior, frente a 0,0474 con los parámetros elegidos fijos, en los mismos pliegues (la misma combinación en los 5 pliegues; con la mitad de los episodios) | `08_cv_anidada.csv` |
| Complejidad | De 7 a 255 hojas, el MAE de validación baja de 0,065 a 0,041 y el de entrenamiento, de 0,058 a 0,020 | `08_curva_validacion.csv` |
| Sin las variables del aire anterior | Lineal: 0,122 → 0,483 °C. *Gradient boosting* ajustado: 0,041 → 0,168 °C | `08_retardo.csv` |
| Edificios nuevos (entrenado con 5, medido en 6) | MAE 0,025 °C frente a 0,268 de la referencia. Área ROC 0,998 | `08_edificios_nuevos.csv` |
| Más datos | De 300.000 a un millón de filas el MAE en edificios nuevos pasa de 0,0252 a 0,0243 °C (−3,3 %) | `08_curva_aprendizaje.csv` |
| Variables que más pesan | efecto esperado del aire del paso anterior; efecto esperado del aire de dos pasos antes; cambio de temperatura en el paso anterior | `08_importancia.csv` |
| Umbral del clasificador | 0,17 (máximo de F2 fuera de pliegue): *recall* 0,987 y precisión 0,961; con 0,50, 0,976 y 0,983 | `08_umbral.csv` |

### Comparación con las referencias de control de la guía

| Cifra | Aquí | Guía | |
|---|---|---|---|
| MAE de «nada cambia» | 0,742 | 0,73 | dentro del rango |
| MAE del lineal | 0,122 | 0,122 | dentro del rango |
| MAE del *gradient boosting* sin ajustar | 0,058 | 0,058 | dentro del rango |
| MAE del bosque | 0,042 | 0,042 | dentro del rango |
| MAE del *gradient boosting* ajustado | 0,041 | 0,044 | dentro del rango |
| F1 de la persistencia | 0,858 | 0,86 | dentro del rango |
| Área ROC de la logística | 0,863 | 0,863 | dentro del rango |
| Área ROC del bosque y del *gradient boosting* | 0,997 y 0,997 | 0,997 | dentro del rango |

## Conclusión
Se confirma. **Modelos finales: Gradient boosting ajustado para los dos objetivos.**

- En regresión la mejor media es la de la red neuronal (0,038 °C). El *gradient boosting* ajustado queda a
  0,0035 °C, dentro de la desviación entre edificios de la red (0,0058 °C),
  y la regla lo prefiere por ser más sencillo. En clasificación tiene la mejor media.
- El modelo lineal acierta menos que la persistencia en clasificación (F1 de 0,804 frente a 0,858):
  que una zona se salga depende de umbrales.
- El bosque y el *gradient boosting* ajustado fallan el doble en validación que en entrenamiento
  (2,0 y 2,1 veces):
  memorizan parte del entrenamiento. Se informa del error de validación, no del de entrenamiento.
- Lo que más aporta no es el algoritmo, sino las variables del aire anterior: sin ellas el error se multiplica por
  4,1.
- Los modelos finales se entrenan con los cinco edificios del kit y los seis nuevos de desarrollo (500.000 filas).
  Ocupan 3,6 y 6,9 MB. Los secundarios, solo con los del kit,
  sirven para medir cuánto aporta ver más edificios (notebook 09).

## Registro
No hay filas en `runs.csv`, porque no se simula. Resultados en `results/metrics/08_*`, figuras en `results/figures/08_modelos_*.png` y modelos en
`models/p4_*.joblib`, descritos en `models/p4_modelos.json`. Para repetirlo:
`jupyter nbconvert --to notebook --execute --inplace notebooks/08_modelos.ipynb` (unos 55 minutos con 8 hilos; con `SBUE_RAPIDO=1`, 10 minutos y sin guardar nada).
