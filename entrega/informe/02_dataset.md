<!-- Borrador P2. Sección 2 del informe PDF. -->
# 2. El dataset

## 2.1. Origen

No se usan datos externos. El dataset se genera simulando los 30 escenarios del kit, que combinan seis edificios
con datos meteorológicos horarios reales de 2023 de cinco estaciones. Los ficheros que produce el kit resumen cada
episodio, pero no guardan todo lo que ve el controlador ni lo que decide. Por eso se ha programado un registrador
que almacena, en cada paso, la observación completa y la acción.

## 2.2. Diseño de la generación

Cada escenario se simula 30 días (8640 pasos de cinco minutos) con ocho políticas: **240 episodios** y algo más
de dos millones de pasos de simulación.

| Política | Qué aporta |
|---|---|
| `pid_water` | Un buen controlador de referencia |
| `fixed_setpoint` | Otro régimen: consigna fija, sin modo de ahorro |
| `all_off` | El edificio sin climatizar, es decir, su comportamiento pasivo |
| `explorer` | `pid_water` con perturbaciones aleatorias que cambian cada hora |
| `v1` | El controlador del equipo |
| `pid` y `bang_bang` | Otras dos referencias del kit, la segunda con acciones extremas |
| `explorer_v1` | `v1` con perturbaciones, que además encienden o apagan equipos al azar |

La variedad es deliberada. Si todos los datos vinieran de un único controlador, la acción sería siempre función
del estado y ningún modelo podría aprender qué efecto tiene cada una por separado. Las perturbaciones de
los dos exploradores rompen esa dependencia.

## 2.3. Tablas

| Tabla | Una fila es… | Filas |
|---|---|---|
| `zona_paso` | una zona en un paso | 111.628.800 |
| `edificio_paso` | un edificio en un paso | 2.073.600 |
| `zona_estatica` | una zona | 323 |

`zona_paso` es la tabla principal. Cada fila reúne el estado de la zona y del edificio, la acción aplicada y los
dos objetivos: `dT_next`, el cambio de temperatura en el paso siguiente, y `out_of_band_next_1h`, que vale 1 si la
zona sale de su banda en algún momento de la hora siguiente.

`edificio_paso` contiene la recompensa y sus componentes. `zona_estatica` describe cada zona con su *firma
térmica*, es decir, cómo evoluciona su temperatura con los equipos apagados, y sirve para la parte no supervisada.

Los datos se guardan en formato Parquet, que conserva los tipos y permite leer solo las columnas necesarias.

## 2.4. Alineación temporal

Un desfase de un solo paso entre estado, acción y objetivo arruinaría cualquier modelo sin dar ningún error
visible. La regla es que la fila del paso *t* contiene lo que se observaba **antes** de decidir, la acción
decidida y, solo como objetivo, la temperatura resultante. El registrador comprueba esta alineación en todos los
pasos comparando dos fuentes independientes, y rechaza el episodio si difieren en más de 0,0001 °C.

Los 240 episodios la cumplen; la mayor diferencia es de 0,00002 °C.

También se compararon 120 episodios con las puntuaciones que publican los autores del kit, y la mayoría no coincidía. La causa es que
esas cifras son anteriores a tres cambios del simulador. Con la versión antigua del kit se reprodujeron los veinte casos
probados. Por eso todas las comparaciones de este trabajo usan controladores ejecutados con el mismo simulador.

## 2.5. Ampliación con edificios nuevos

Seis edificios son pocos para saber si un modelo generaliza. Con el generador del kit se crearon otros ocho, y se añadió un clima que
no aparece en el resto de los datos, el de Minneapolis. Son 36 escenarios más, con tres políticas cada uno: 108 episodios y 42 millones de filas.

## 2.6. Particiones

| Partición | Edificios | Uso |
|---|---|---|
| Entrenamiento y validación | building_train_1, 2, 4, 5 y 8 | Validación cruzada de cinco pliegues, uno por edificio |
| Entrenamiento adicional | Seis edificios nuevos | Comprobar si con más edificios se generaliza mejor |
| Test final | building_train_7 | Una única evaluación, al terminar |
| Test ampliado | Dos edificios nuevos y todo Minneapolis | Generalización a edificios y clima desconocidos |

El reparto de los edificios nuevos se decidió antes de simularlos.

Se parte por edificio porque lo que interesa es generalizar a edificios nuevos. Con una partición aleatoria de
filas, dos instantes consecutivos de la misma zona, casi idénticos, podrían caer uno en entrenamiento y otro en
validación, y el error medido sería artificialmente bajo.

## 2.7. Medidas contra la fuga de información

- Las variables de entrada solo usan información del paso actual o de pasos anteriores.
- Se excluyen los identificadores de edificio, clima, política y zona, para que el modelo no los memorice.
- El escalado se ajusta solo con los datos de entrenamiento de cada pliegue.
- La temperatura de impulsión medida durante el paso es válida para el modelo térmico, pero no para un
  controlador, que no la conoce antes de decidir.
- La firma térmica exige haber simulado antes el edificio apagado. Si un modelo la usa, debe indicarse.

## 2.8. Limitaciones

Son datos simulados: heredan las simplificaciones del simulador. Las fechas de inicio
se reparten por todo el año, pero cada combinación de edificio y clima se observa en una sola época, de modo que
clima y estación del año quedan en parte mezclados. Los edificios nuevos salen del mismo generador, así que tampoco
demuestran que los modelos sirvan en un edificio real. Como los pliegues son pocos, el resultado de cada uno debe mostrarse por separado, además de la media.

*Detalle: `docs/CONTRATO_DATOS.md` y `notebooks/03_dataset.ipynb`.*
