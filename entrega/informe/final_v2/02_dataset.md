# Descripción del dataset

No usamos datos externos: generamos el dataset con el simulador. El kit solo guarda un resumen de cada episodio, así que programamos un registrador que almacena, en cada paso, la observación completa y la acción.

Simulamos los {{n:ds_escenarios_kit}} escenarios del kit (6 edificios con 5 climas; {{n:ds_episodios_kit}} episodios de 30 días) con ocho políticas: las cuatro referencias del kit, el edificio apagado, nuestra política v1 y dos «exploradoras» con perturbaciones al azar. Con un único controlador, ningún modelo podría aprender el efecto de la acción. Para medir la generalización creamos otros ocho edificios con el generador del kit y añadimos un clima nuevo, el de Minneapolis: {{n:ds_episodios_nuevos}} episodios más.

La unidad de análisis es **una zona en un paso de cinco minutos**. La tabla completa tiene {{n:ds_filas_kit}} de filas de los edificios del kit y {{n:ds_filas_nuevos}} de los nuevos. Cada fila tiene {{n:ds_variables}} variables de entrada ({{n:pre_continuas}} continuas, {{n:pre_binarias}} binarias y {{n:pre_fisicas}} añadidas tras el análisis exploratorio), de cuatro tipos: el **estado de la zona** (su temperatura actual y las anteriores, y la distancia a la banda de confort), la **acción aplicada** (compuerta, recalentamiento y órdenes a la climatizadora), el **contexto** (temperatura exterior, hora, día y ocupación) y el **aire recibido en los pasos anteriores**, que resultó decisivo (sección 3.1). Son las que se conocen al principio del paso, cuando se decide la orden: las {{n:pre_posteriores}} que se miden durante el paso (la temperatura de impulsión del aire y su diferencia con la zona) se descartan (sección 3.3).

Los objetivos son dos: el cambio de temperatura en el paso siguiente y si la zona sale de su banda durante la hora siguiente, que ocurre en el {{n:ds_positivos_pct}} de las filas: las clases están equilibradas.

Para modelar usamos muestras de filas que caben en el repositorio (carpetas `data/sample` y `data/ampliado`), con las particiones de la {{tab:particiones}}. **Partimos por edificio completo**, porque interesa acertar en edificios que el modelo no conoce. Con una partición al azar, dos instantes consecutivos de la misma zona, casi idénticos, caerían uno en entrenamiento y otro en validación, y el error saldría artificialmente bajo.

{{equipo:datos_completos}}

Tabla[particiones]: Particiones del dataset. Todas tienen las mismas columnas.
{anchos=3.2,1.8,5.0,5.0}
| Partición | Filas | Edificios | Uso |
|---|---:|---|---|
| **Desarrollo** | {{n:part_trainval_filas}} | 5 del kit | Validación cruzada por edificio |
| **Edificios nuevos** | {{n:part_nuevos_filas}} | 6 nuevos | Generalización y modelos finales |
| **Test del kit** | {{n:part_test_kit_filas}} | 1 del kit, reservado | Comprobación secundaria: confirmó hipótesis del análisis |
| **Test ampliado** | {{n:part_test_nuevo_filas}} | 2 nuevos, y Minneapolis en 2 del kit | Evaluación independiente: no intervino en nada |
