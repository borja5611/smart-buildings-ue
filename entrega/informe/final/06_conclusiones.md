# Conclusiones

**Qué ha funcionado.**

- **Predecir la temperatura de una zona.** El modelo final falla {{n:test_kit_reg_final_mae}} °C en un edificio que no había visto, {{n:test_kit_reg_veces}} veces menos que la referencia, y {{n:test_nuevo_ec_reg_veces}} veces menos con edificio y clima nuevos a la vez.
- **Avisar de que una zona saldrá de su banda.** El clasificador alcanza un F1 de {{n:test_kit_cls_final_f1}} en el test, frente a {{n:test_kit_cls_pers_f1}} de la persistencia, y avisa de casos que la persistencia no puede ver.
- **Entender los datos antes de modelar.** El retardo del sensor, hallado en el análisis exploratorio, vale más que cambiar de algoritmo: sin sus variables el error de predicción se multiplica por {{n:ret_hgba_veces}}, y sin él la puntuación de la política v2 sube de {{n:ctrl_abl_v2}} a {{n:ctrl_abl_sin_retardo}}.
- **Controlar con un modelo entrenado.** La política v2 baja la puntuación de {{n:ctrl_kit_pidwater_media}} a {{n:ctrl_kit_v2_media}} y gana en todos los escenarios, también en los nuevos.

**Qué no ha funcionado.**

- La política v1 no mejora de forma concluyente a la mejor referencia, y la v3 no superó el mínimo fijado y se descartó.
- Agrupar las zonas da grupos poco separados (silueta de {{n:clu_silueta}}), y usar el grupo como variable no mejora la predicción.
- Más filas de los mismos edificios apenas cambian el error ({{n:apr_cambio_1m_pct}}), y más edificios no lo cambian en el edificio de test del kit; solo ayudan en los edificios nuevos ({{n:test_nuevo_reg_final_vs_kit_pct}}).
- Los cambios bruscos siguen siendo difíciles: las filas con saltos de más de 5 °C son el {{n:err_cambio_real_c_mas_de_5_filas_pct}} y acumulan el {{n:err_cambio_real_c_mas_de_5_parte_pct}} del error.

**Limitaciones.** Todo es simulado: los modelos y la política se han aprendido y medido con el mismo simulador, y los edificios nuevos salen del mismo generador. La firma térmica no estaría disponible en un edificio real. Los modelos se han entrenado con muestras de filas, cada combinación de edificio y clima se observa en una sola época del año y, con frío extremo, la política v2 no llega a tiempo.

**Siguientes pasos.** Usar el clasificador como alarma temprana dentro de v2, para adelantar el arranque solo donde haga falta. Probar aprendizaje por refuerzo (Q-learning o DQN) partiendo del modelo térmico, que permite entrenar sin simular cada paso. Antes de un edificio real, vigilar la deriva de los datos y desplegar en sombra, con la mejor referencia del kit como respaldo. Y simular más edificios y más de un año de clima.
