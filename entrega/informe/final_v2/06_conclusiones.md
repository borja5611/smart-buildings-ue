# Conclusiones

**Qué ha funcionado.**

- **Predecir la temperatura de una zona.** El modelo final falla {{n:test_nuevo_reg_final_mae}} °C en edificios y un clima que no había visto, {{n:test_nuevo_reg_veces}} veces menos que la referencia, usando solo lo que se sabe al predecir.
- **Avisar de que una zona saldrá de su banda.** El clasificador alcanza un F1 de {{n:test_nuevo_cls_final_f1}} en el test independiente, frente a {{n:test_nuevo_cls_pers_f1}} de la persistencia, y de {{n:test_alarma_ind_dentro_f1}} en las zonas que aún están dentro, que la persistencia no avisa nunca.
- **Entender los datos antes de modelar.** El retardo del sensor, hallado en el análisis exploratorio, vale más que cambiar de algoritmo: sin sus variables el error se multiplica por {{n:ret_hgba_veces}}.
- **Controlar con un modelo entrenado.** La política v2 baja la puntuación de {{n:ctrl_kit_pidwater_media}} a {{n:ctrl_kit_v2_media}}, gana en todos los escenarios, también en los nuevos, y cuesta un {{n:en_usd_ahorro_pct}} menos en dólares.

**Qué no ha funcionado.**

- La v1 no mejora de forma concluyente a la mejor referencia y la v3 se descartó. Los grupos de zonas están poco separados (silueta de {{n:clu_silueta}}) y no mejoran la predicción.
- Más filas de los mismos edificios apenas cambian el error ({{n:apr_cambio_1m_pct}}); más edificios solo ayudan en los nuevos ({{n:test_nuevo_reg_final_vs_kit_pct}}).
- Los cambios bruscos siguen siendo difíciles: las filas con saltos de más de 5 °C son el {{n:err_cambio_real_c_mas_de_5_filas_pct}} y acumulan el {{n:err_cambio_real_c_mas_de_5_parte_pct}} del error.

**Limitaciones.** Todo es simulado, con el mismo simulador y generador de edificios. El clima nuevo es solo Minneapolis; el test se abrió dos veces y el edificio del kit reservado no es del todo independiente. Las zonas «anómalas» son rarezas estadísticas y la firma térmica no existiría en un edificio real. Cada edificio y clima se observa en una sola época del año, y v2 sigue el horario, no la ocupación, y no llega a tiempo con frío extremo.

**Siguientes pasos.** Corregir la lectura de la ocupación en v2 y usar el clasificador como alarma para adelantar el arranque donde haga falta. Probar aprendizaje por refuerzo (Q-learning o DQN) sobre el modelo térmico. Antes de un edificio real, vigilar la deriva y desplegar en sombra, con la mejor referencia como respaldo. Y simular más edificios y más de un año de clima.
