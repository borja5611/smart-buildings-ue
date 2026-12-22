# Resultados y evaluación

## Grupos de zonas y anomalías

Cada zona tiene una *firma térmica*: tres medidas tomadas con el edificio apagado, que dicen cuánto cambia su temperatura por sí sola, cuánto la arrastra el exterior y cuánto varía ese cambio. Con ella agrupamos mediante K-means (Lloyd, 1982) las {{n:clu_zonas}} zonas de desarrollo (notebook 09). La silueta (Rousseeuw, 1987) más alta, {{n:clu_silueta}}, sale con {{n:clu_k}} grupos ({{fig:informe_clusters}}). Es un valor moderado: **hay grupos, pero poco separados**, y el agrupamiento jerárquico de Ward coincide con K-means solo en parte (índice de Rand ajustado de {{n:clu_ari}}). Las zonas forman más bien un continuo, de las {{n:clu_expuestas_zonas}} más **expuestas** al exterior, que sin climatizar cambian {{n:clu_expuestas_deriva}} °C por hora, a las {{n:clu_protegidas_zonas}} más **protegidas** ({{n:clu_protegidas_deriva}} °C).

![Figura: Grupos de zonas. Izquierda: silueta e inercia según el número de grupos. Centro y derecha: firma térmica de cada zona, con su grupo y las zonas anómalas.](results/figures/informe_clusters.png){ancho=15}

Un *isolation forest* (Liu et al., 2008) marca las {{n:ano_n}} zonas más raras, {{n:ano_edificio_principal_n}} de ellas del mismo edificio: el exterior las arrastra {{n:ano_acoplamiento_veces}} veces más que a una zona normal. Le pedimos el 3 % más raro, así que son **singularidades estadísticas**, no averías comprobadas.

**Uso combinado con los modelos supervisados.** La primera prueba: el modelo de regresión predice peor en las zonas anómalas. Su error fuera de pliegue es de {{n:ano_mae_anomalas}} °C (intervalo del 95 %: {{n:ano_mae_anomalas_ic}}), frente a {{n:ano_mae_normales}} °C en las normales ({{n:ano_mae_normales_ic}}). La segunda: añadir el grupo como variable, recalculado dentro de cada pliegue para no filtrar información. El error cambia un {{n:var_grupo_cambio_pct}}, y con la firma sin agrupar, un {{n:var_firma_cambio_pct}}: **no aporta**. Además, la firma exige simular el edificio apagado, algo que no se tendría en un edificio real. Los modelos finales no la usan.

**Deriva.** Antes de evaluar comparamos, con la prueba de Kolmogórov-Smirnov, las {{n:der_n}} variables que más pesan entre los edificios del kit y los nuevos. En {{n:der_n_sobre_01}} la distancia pasa de 0,1; la que más cambia es la {{n:der_1_variable}} ({{n:der_1_ks}}): los edificios nuevos tienen zonas más grandes. Aun así, el modelo se sostiene en ellos (sección 5.2).

## Evaluación final en el test

Con el test no se eligió ni se ajustó nada: los modelos, el umbral y las decisiones estaban cerrados y su huella, guardada. Dos precisiones. **La evaluación independiente es la de los edificios nuevos y Minneapolis**, que no intervinieron en nada; el edificio del kit reservado confirmó tres hipótesis del análisis, así que es una comprobación secundaria. Y **el test se abrió dos veces**: tras la primera ({{n:sello_fecha_anterior}}) retiramos las dos variables medidas durante el paso, repetimos la selección con las mismas reglas, registradas antes, y lo abrimos de nuevo. El error cambió entre un {{n:ad_mae_cambio_min}} y un {{n:ad_mae_cambio_max}} según el caso, y el F1 entre {{n:ad_f1_cambio_min}} y {{n:ad_f1_cambio_max}}: las conclusiones son las mismas. La {{tab:test}} separa cuatro casos (`results/metrics/09_test_*.csv`).

Tabla[test]: Evaluación final. Regresión: error medio (MAE, en °C) del modelo y de la referencia «nada cambia». Clasificación: modelo final con el umbral elegido, frente a la persistencia.
{anchos=5.0,1.4,1.5,1.5,1.3,1.4,1.4,1.5}
| Caso | Filas | MAE ref. | MAE modelo | Mejora | F1 persist. | F1 modelo | Área ROC |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Edificio y clima nuevos** | {{n:test_nuevo_ec_filas}} | {{n:test_nuevo_ec_reg_nada_mae}} | {{n:test_nuevo_ec_reg_final_mae}} | × {{n:test_nuevo_ec_reg_veces}} | {{n:test_nuevo_ec_cls_pers_f1}} | {{n:test_nuevo_ec_cls_final_f1}} | {{n:test_nuevo_ec_cls_final_auc}} |
| **Edificio nuevo, clima conocido** | {{n:test_nuevo_e_filas}} | {{n:test_nuevo_e_reg_nada_mae}} | {{n:test_nuevo_e_reg_final_mae}} | × {{n:test_nuevo_e_reg_veces}} | {{n:test_nuevo_e_cls_pers_f1}} | {{n:test_nuevo_e_cls_final_f1}} | {{n:test_nuevo_e_cls_final_auc}} |
| **Edificio conocido, clima nuevo** | {{n:test_nuevo_c_filas}} | {{n:test_nuevo_c_reg_nada_mae}} | {{n:test_nuevo_c_reg_final_mae}} | × {{n:test_nuevo_c_reg_veces}} | {{n:test_nuevo_c_cls_pers_f1}} | {{n:test_nuevo_c_cls_final_f1}} | {{n:test_nuevo_c_cls_final_auc}} |
| **Edificio del kit (secundaria)** | {{n:test_kit_filas}} | {{n:test_kit_reg_nada_mae}} | {{n:test_kit_reg_final_mae}} | × {{n:test_kit_reg_veces}} | {{n:test_kit_cls_pers_f1}} | {{n:test_kit_cls_final_f1}} | {{n:test_kit_cls_final_auc}} |

En el test independiente, el modelo de regresión falla {{n:test_nuevo_reg_final_mae}} °C, unas {{n:test_nuevo_reg_veces}} veces menos que suponer que nada cambia. Los errores de distintos casos no se comparan entre sí, porque en unos la temperatura cambia más que en otros; lo comparable es la mejora sobre la referencia ({{fig:09_eval_regresion}}). Con los mismos edificios nuevos, la mejora es parecida con clima conocido y con Minneapolis ({{n:test_nuevo_e_reg_veces_1}} y {{n:test_nuevo_ec_reg_veces_1}} veces): en estos edificios, ese clima no añade una dificultad apreciable, aunque un solo clima nuevo no basta para generalizar. En el edificio del kit reservado falla {{n:test_kit_reg_final_mae}} °C ({{n:test_kit_reg_veces}} veces menos que la referencia), dentro del rango de la validación por edificio ({{n:cv_reg_final_edificio_min}} a {{n:cv_reg_final_edificio_max}} °C).

El modelo secundario, entrenado solo con los cinco edificios del kit, falla lo mismo que el final en el edificio de test ({{n:test_kit_reg_kit_mae}} °C) y más en el test ampliado ({{n:test_nuevo_reg_kit_mae}} frente a {{n:test_nuevo_reg_final_mae}} °C): ver más edificios ayuda donde el edificio es distinto. El clasificador supera a la persistencia en los cuatro casos; se mide en las filas con etiqueta válida ({{n:test_nuevo_cls_filas}} en el test independiente y {{n:test_kit_cls_filas}} en el edificio del kit). **La cifra que importa para una alarma** es la de las zonas que aún están dentro de su banda, donde la persistencia no avisa nunca: en el test independiente ({{n:test_alarma_ind_dentro_filas}} filas), precisión de {{n:test_alarma_ind_dentro_precision}}, *recall* de {{n:test_alarma_ind_dentro_recall}} y F1 de {{n:test_alarma_ind_dentro_f1}}; en el edificio del kit, F1 de {{n:test_alarma_kit_dentro_f1}}. Ahí, bajar el umbral de 0,50 a {{n:umb_valor}} evita {{n:test_alarma_ind_evita}} omisiones a cambio de {{n:test_alarma_ind_extra}} falsas alarmas.

![Figura: Regresión en el test. Izquierda: cambio predicho frente al real. Derecha: error del modelo y de la referencia por tipo de caso y por tamaño del cambio real.](results/figures/09_eval_regresion.png){ancho=14}

## Dónde falla y por qué

Partimos el error del test por varios criterios, siempre junto a la referencia. Destacan cuatro cortes, cada uno con su causa más probable (el resto está en `09_errores_cortes.csv`):

- **Tamaño del cambio.** Donde la temperatura cambia menos de 0,1 °C, el modelo falla {{n:err_cambio_real_c_menos_de_0_1_mae}} °C; donde cambia más de 5 °C, {{n:err_cambio_real_c_mas_de_5_mae}} °C. Estas filas son el {{n:err_cambio_real_c_mas_de_5_filas_pct}} del total y acumulan el {{n:err_cambio_real_c_mas_de_5_parte_pct}} del error: son los saltos que provocan los equipos al arrancar o al cambiar de golpe. Aun así, ahí el modelo mejora {{n:err_cambio_real_c_mas_de_5_veces}} veces a la referencia.
- **Política que generó los datos.** La más difícil es `{{n:err_politica_peor_nombre}}` ({{n:err_politica_peor_mae}} °C), que enciende y apaga de golpe, y la más fácil, `{{n:err_politica_mejor_nombre}}` ({{n:err_politica_mejor_mae}} °C), con el edificio apagado. El error sigue al tamaño de los cambios que provoca cada política.
- **Climatizadora.** En marcha, el error es de {{n:err_climatizadora_en_marcha_mae}} °C; parada, de {{n:err_climatizadora_parada_mae}} °C. Parada, la zona solo deriva despacio; en marcha, la respuesta depende de la compuerta, del caudal y del recalentamiento.
- **Ciudad.** El error va de {{n:err_ciudad_mejor_mae}} °C en {{n:err_ciudad_mejor_nombre}} a {{n:err_ciudad_peor_mae}} °C en {{n:err_ciudad_peor_nombre}}. Este corte mezcla el clima con el edificio, porque cada ciudad se simuló con edificios distintos: no permite culpar solo al clima.

En clasificación ({{fig:09_eval_clasificacion}}), se quedan sin aviso {{n:fn_total}} de las {{n:fn_positivos}} situaciones en que una zona acaba saliendo de su banda (el {{n:fn_total_pct}}); con el umbral de 0,50 habrían sido {{n:fn_total_u50}}. El {{n:fn_dentro_parte_pct}} de esos fallos son zonas que ahora están dentro de la banda: es el caso difícil, porque hay que anticipar un cambio, y el que la persistencia no avisa nunca. Por último, solo {{n:peor_zona_con_firma}} de las cinco zonas del test con más error tienen firma térmica, y {{n:peor_zona_anomalas}} de ellas son singulares para el detector, que se ajustó sin verlas.

![Figura: Clasificación en el test. Izquierda: matriz de confusión con el umbral elegido. Derecha: curvas ROC de cada tipo de caso.](results/figures/09_eval_clasificacion.png){ancho=12}

## Resultados de control

La {{tab:control}} compara las políticas en episodios de 30 días (notebook 07; `results/metrics/control_resumen.csv`). Cada comparación es pareada, en los mismos escenarios, con su intervalo de confianza del 95 %. El evaluador oficial del kit da a v2 la misma puntuación que nuestro registrador en los {{n:ctrl_oficial_iguales}} escenarios en que lo comprobamos.

Tabla[control]: Puntuación media de las políticas (menor es mejor) y diferencia pareada. «Ref.» es la mejor referencia del kit.
{anchos=4.5,1.8,1.3,1.3,1.9,3.2,1.0}
| Escenarios | Políticas | Media | Rival | Diferencia | IC 95 % | Gana |
|---|---|---:|---:|---:|---|---:|
| **{{n:ctrl_kit_n}} del kit** | v2 y ref. | {{n:ctrl_kit_v2_media}} | {{n:ctrl_kit_pidwater_media}} | {{n:ctrl_kit_v2_vs_pidwater_dif}} | {{n:ctrl_kit_v2_vs_pidwater_ic}} | {{n:ctrl_kit_v2_vs_pidwater_gana}} |
| **{{n:ctrl_kit_n}} del kit** | v2 y v1 | {{n:ctrl_kit_v2_media}} | {{n:ctrl_kit_v1_media}} | {{n:ctrl_kit_v2_vs_v1_dif}} | {{n:ctrl_kit_v2_vs_v1_ic}} | {{n:ctrl_kit_v2_vs_v1_gana}} |
| **{{n:ctrl_kit_n}} del kit** | v1 y ref. | {{n:ctrl_kit_v1_media}} | {{n:ctrl_kit_pidwater_media}} | {{n:ctrl_kit_v1_vs_pidwater_dif}} | {{n:ctrl_kit_v1_vs_pidwater_ic}} | {{n:ctrl_kit_v1_vs_pidwater_gana}} |
| **{{n:ctrl_kittest_n}} del edificio de test** | v2 y ref. | {{n:ctrl_kittest_v2_media}} | {{n:ctrl_kittest_pidwater_media}} | {{n:ctrl_kittest_v2_vs_pidwater_dif}} | {{n:ctrl_kittest_v2_vs_pidwater_ic}} | {{n:ctrl_kittest_v2_vs_pidwater_gana}} |
| **{{n:ctrl_nuevo_n}} con edificio o clima nuevo** | v2 y ref. | {{n:ctrl_nuevo_v2_media}} | {{n:ctrl_nuevo_pidwater_media}} | {{n:ctrl_nuevo_v2_vs_pidwater_dif}} | {{n:ctrl_nuevo_v2_vs_pidwater_ic}} | {{n:ctrl_nuevo_v2_vs_pidwater_gana}} |

**La política v2 reduce la puntuación media de {{n:ctrl_kit_pidwater_media}} a {{n:ctrl_kit_v2_media}} frente a la mejor referencia del kit; la diferencia es de {{n:ctrl_kit_v2_vs_pidwater_dif}}, con un intervalo del 95 % {{n:ctrl_kit_v2_vs_pidwater_ic}}.** Gana en los {{n:ctrl_kit_n}} escenarios, y en los {{n:ctrl_nuevo_n}} con edificios o climas que no había visto ({{fig:informe_control}}). Gana por tres motivos. Cuenta con el retardo del sensor: sin esa pieza, su puntuación sube de {{n:ctrl_abl_v2}} a {{n:ctrl_abl_sin_retardo}} en los {{n:ctrl_abl_n}} escenarios en que lo probamos. No oscila, porque prevé el efecto de cada orden. Y gasta menos, con un malestar casi nulo: la parte de coste energético de la puntuación baja un {{n:en_norm_ahorro_pct}}. En unidades físicas, en los {{n:ctrl_kit_n}} escenarios cuesta {{n:en_usd_v2}} $ frente a {{n:en_usd_pidwater}} $ ({{n:en_usd_ahorro_pct}} menos), consume {{n:en_mwh_v2}} MWh frente a {{n:en_mwh_pidwater}} ({{n:en_kwh_ahorro_pct}} menos) y emite {{n:en_carbono_ahorro_pct}} menos carbono.

![Figura: Puntuación media de cada política en los 30 escenarios del kit.](results/figures/informe_control.png){ancho=10}

No todo salió. La v1 tiene mejor media que la mejor referencia, pero su intervalo incluye el cero: no es concluyente. La v3 mejoraba a la v2 un {{n:v3_kit_mejora}} en {{n:v3_kit_n}} escenarios del kit y un {{n:v3_nuevos_mejora}} en {{n:v3_nuevos_n}} de edificios nuevos, por debajo del 2 % fijado de antemano, y se descartó. Y v2 tiene dos límites: en su peor escenario ({{n:ctrl_kit_v2_peor}}), un edificio en Fairbanks, las zonas siguen frías al llegar la gente, y sigue el horario en lugar de la ocupación (sección 3.4).
