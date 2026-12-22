# Modelos utilizados y justificación

## Referencias y cinco modelos por objetivo

Antes de entrenar fijamos con qué comparar: en regresión, suponer que la temperatura no cambia; en clasificación, la persistencia (la zona seguirá como está, dentro o fuera de su banda). Para cada objetivo comparamos cinco modelos de familias distintas ({{tab:modelos}}), con los mismos pliegues, variables y métricas.

Tabla[modelos]: Modelos comparados en los dos objetivos.
{anchos=4.0,7.0,4.0}
| Modelo | Por qué puede encajar | Desventaja |
|---|---|---|
| **Lineal** (Ridge y logística) | Basta si la física es casi lineal (Hoerl y Kennard, 1970) | No recoge umbrales |
| **Árbol de decisión** | Aprende reglas con umbrales, como un controlador | Inestable; predice a escalones |
| **Bosque aleatorio** | Promedia árboles y corrige esa inestabilidad (Breiman, 2001) | Pesado; tiende a memorizar |
| ***Gradient boosting*** | Cada árbol corrige a los anteriores (Friedman, 2001; Ke et al., 2017) | Sobreajusta si no se detiene |
| **Red neuronal** (dos capas) | Aproxima relaciones suaves no lineales | La menos interpretable |

## Resultados de la validación

La {{tab:validacion}} y la {{fig:informe_comparacion}} recogen la validación por edificio (notebook 08; `results/metrics/08_cv_regresion.csv` y `08_cv_clasificacion.csv`).

Tabla[validacion]: Validación por edificio: media ± desviación entre edificios. Entre paréntesis, el error de entrenamiento.
{anchos=4.4,4.6,3.0,3.0}
| Modelo | MAE (°C) | F1 | Área ROC |
|---|---|---|---|
| **Referencia** | {{n:cv_reg_nada_mae_pm}} | {{n:cv_cls_pers_f1_pm}} | {{n:cv_cls_pers_auc_pm}} |
| **Lineal** | {{n:cv_reg_lineal_mae_pm}} ({{n:cv_reg_lineal_mae_train}}) | {{n:cv_cls_lineal_f1_pm}} | {{n:cv_cls_lineal_auc_pm}} |
| **Árbol** | {{n:cv_reg_arbol_mae_pm}} ({{n:cv_reg_arbol_mae_train}}) | {{n:cv_cls_arbol_f1_pm}} | {{n:cv_cls_arbol_auc_pm}} |
| **Bosque** | {{n:cv_reg_bosque_mae_pm}} ({{n:cv_reg_bosque_mae_train}}) | {{n:cv_cls_bosque_f1_pm}} | {{n:cv_cls_bosque_auc_pm}} |
| ***Gradient boosting*** | {{n:cv_reg_hgb_mae_pm}} ({{n:cv_reg_hgb_mae_train}}) | {{n:cv_cls_hgb_f1_pm}} | {{n:cv_cls_hgb_auc_pm}} |
| **Red neuronal** | {{n:cv_reg_mlp_mae_pm}} ({{n:cv_reg_mlp_mae_train}}) | {{n:cv_cls_mlp_f1_pm}} | {{n:cv_cls_mlp_auc_pm}} |
| ***Gradient boosting* ajustado** | {{n:cv_reg_hgba_mae_pm}} ({{n:cv_reg_hgba_mae_train}}) | {{n:cv_cls_hgba_f1_pm}} | {{n:cv_cls_hgba_auc_pm}} |

![Figura: Validación por edificio. Izquierda: error de los modelos de regresión. Derecha: F1 y área ROC de los clasificadores.](results/figures/informe_comparacion.png){ancho=15}

En regresión, todos mejoran con mucho a la referencia, pero el lineal y el árbol se quedan lejos de los demás. La menor media es la de la {{n:cv_reg_mejor_nombre}}, que además es la que menos varía entre edificios. En clasificación, **el modelo lineal acierta menos que la persistencia** (F1 de {{n:cv_cls_lineal_f1}} frente a {{n:cv_cls_pers_f1}}), porque que una zona se salga depende de umbrales, y los demás modelos quedan casi empatados.

## Optimización y sobreajuste

Ajustamos el modelo lineal con una búsqueda en rejilla y el *gradient boosting* con una búsqueda aleatoria, siempre validando por edificio. El espacio del *gradient boosting* tiene {{n:hpo_espacio}} combinaciones de {{n:hpo_parametros}} hiperparámetros (tasa de aprendizaje, hojas por árbol, filas mínimas por hoja, regularización L2 y número de árboles); probamos {{n:hpo_reg_intentos}} en regresión y {{n:hpo_cls_intentos}} en clasificación, con parada temprana. En regresión, el ajuste baja el error un {{n:hpo_reg_mejora_pct}}: de {{n:cv_reg_hgb_mae}} a {{n:cv_reg_hgba_mae}} °C, con {{n:hpo_reg_max_leaf_nodes}} hojas por árbol y una tasa de aprendizaje de {{n:hpo_reg_learning_rate}}. Al lineal la regularización apenas le cambia el error (de {{n:hpo_lineal_reg_mejor}} a {{n:hpo_lineal_reg_peor}} °C en toda la rejilla): su límite no es el ajuste.

Elegir hiperparámetros mirando la validación puede inflar el resultado. Lo medimos repitiendo la búsqueda dentro de cada pliegue (validación anidada, en los dos objetivos). Para que cupiera en tiempo, cada búsqueda interior prueba {{n:anid_n_iter}} combinaciones y usa {{n:anid_datos}}, así que es una comprobación, no una réplica exacta. En regresión, el error en edificios que no intervinieron en nada es de {{n:anid_mae_exterior}} °C, frente a {{n:anid_mae_referencia}} °C con los hiperparámetros elegidos en los mismos pliegues ({{n:anid_diferencia_pct}}); en clasificación, el área ROC es de {{n:anid_cls_auc_exterior}} frente a {{n:anid_cls_auc_referencia}}.

La {{fig:informe_sobreajuste}} muestra el sobreajuste. El bosque falla {{n:cv_reg_bosque_cociente}} veces más en un edificio nuevo que en los suyos, y el *gradient boosting* ajustado, {{n:cv_reg_hgba_cociente}} veces: memorizan parte del entrenamiento, aunque sigan entre los mejores en validación. Dar más hojas a los árboles sigue bajando el error de validación, cada vez menos: de {{n:cval_hojas_penultimo}} a {{n:cval_hojas_max}} hojas baja un {{n:cval_cambio_ultimo_pct}}, menos que la desviación entre edificios, mientras el de entrenamiento baja un {{n:cval_train_cambio_ultimo_pct}}. Contra el sobreajuste usamos cuatro frenos: validar por edificio, la parada temprana del *gradient boosting* y de la red, un mínimo de filas por hoja en los árboles y una regla de elección que prefiere el modelo sencillo.

![Figura: Sobreajuste. Izquierda: error del gradient boosting según la complejidad de sus árboles. Derecha: entrenamiento y validación en cada modelo.](results/figures/informe_sobreajuste.png){ancho=15}

## Cuatro experimentos

- **El retardo del sensor.** Sin las {{n:pre_fisicas}} variables que salieron del análisis exploratorio (incluida la superficie), el *gradient boosting* ajustado falla {{n:ret_hgba_veces}} veces más ({{n:ret_hgba_sin}} frente a {{n:ret_hgba_con}} °C), y el lineal, {{n:ret_lineal_veces}}. Casi todo es el retardo: quitando solo las tres del aire anterior y dejando la superficie, {{n:ret_hgba_veces_sin_aire}} veces. Ningún algoritmo recupera lo que no está en sus variables.
- **Qué se sabe al predecir.** Con las {{n:pre_posteriores}} variables medidas durante el paso, el error era de {{n:disp_post_mae}} °C; sin ellas, {{n:disp_final_mae}} °C ({{n:disp_post_vs_final_pct}} con ellas), y quitando además las {{n:pre_ordenes}} órdenes del paso, {{n:disp_sinord_mae}} °C (área ROC de {{n:disp_sinord_auc}}). El modelo no dependía de lo que aún no se conoce, y puede avisar antes de decidir la orden.
- **Edificios nuevos.** Entrenado con los cinco edificios del kit y medido en los seis nuevos de desarrollo, el modelo falla {{n:nue_reg_hgba_mae}} °C, {{n:nue_reg_veces}} veces menos que la referencia ({{n:nue_reg_nada_mae}} °C).
- **Más datos.** Con un millón de filas de los mismos edificios en lugar de 300.000, el error en edificios nuevos cambia un {{n:apr_cambio_1m_pct}}. Lo que falta no son filas, sino variedad de edificios.

## Variables que más pesan

La importancia por permutación ({{fig:informe_importancia}}) mide cuánto empeora el modelo al desordenar cada variable en un edificio que no ha visto. Las tres primeras son {{n:imp_1_variable}}, {{n:imp_2_variable}} y {{n:imp_3_variable}}, con el {{n:imp_top3_pct}} de la importancia. Es lo que el retardo del sensor hacía esperar.

![Figura: Las diez variables que más pesan en el modelo de regresión (importancia por permutación).](results/figures/informe_importancia.png){ancho=12.5}

## Elección final

La regla se fijó antes de ver los resultados: gana el modelo de mejor media en la validación, salvo que otro más sencillo quede a menos de una desviación entre edificios o de un 5 %. Con ella elegimos el **{{n:final_reg_nombre}}** para la regresión y para la clasificación. En regresión queda a {{n:cv_reg_final_vs_mejor}} °C de la {{n:cv_reg_mejor_nombre}}, dentro de su desviación entre edificios ({{n:cv_reg_margen}} °C), y la regla lo prefiere por ser más sencillo; en clasificación tiene la mejor media. Los modelos finales se entrenan con todos los datos de desarrollo (los cinco edificios del kit y los seis nuevos, con {{n:final_datos}}). El umbral de aviso del clasificador es {{n:umb_valor}} en lugar de 0,50: es el que maximiza F2, que da más peso al *recall*, porque no avisar de una zona que se va a salir es peor que avisar de más. En la validación, ese umbral sube el *recall* de {{n:umb_050_recall}} a {{n:umb_elegido_recall}} y baja la precisión de {{n:umb_050_precision}} a {{n:umb_elegido_precision}}. La cifra exigente es la de las zonas que ahora están dentro de la banda ({{n:cv_alarma_dentro_filas_pct}} de las filas), donde hay que anticipar: F1 de {{n:cv_alarma_dentro_f1}}, frente a {{n:cv_alarma_todas_f1}} con todas.
