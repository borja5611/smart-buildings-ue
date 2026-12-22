# Metodología

## Análisis exploratorio

El análisis (notebook 04) recorre la estadística básica de cada variable, las distribuciones por clima y por política, las correlaciones con los objetivos y los valores extremos. La {{fig:informe_dT_next}} muestra el objetivo de regresión: el {{n:eda_dt_dentro01_pct}} de los cambios no llega a 0,1 °C, pero hay colas largas, de {{n:eda_dt_min}} a +{{n:eda_dt_max}} °C en cinco minutos en la muestra de desarrollo (la figura corta en ±15 °C y deja fuera {{n:eda_dt_fuera15}} filas). No son errores de medida: los provocan los equipos al arrancar o al parar.

![Figura: Distribución del cambio de temperatura de una zona en cinco minutos (escala logarítmica, eje cortado en ±15 °C).](results/figures/informe_dT_next.png){ancho=9.5}

Antes de mirar los datos enunciamos cinco hipótesis ({{tab:hipotesis}}). Al contrastarlas apareció el hallazgo más útil del trabajo, un **retardo de medida**: el sensor de cada zona da la temperatura del principio del paso, así que el efecto de una orden no se ve en su fila, sino en la siguiente. Con la orden de la misma fila, la correlación entre el recalentamiento y el cambio de temperatura es de {{n:eda_h2_misma_fila}}; con la del paso anterior, de {{n:eda_h2_con_retardo}}. En el edificio reservado, que no se usó para plantear la hipótesis, se repite ({{n:eda_h2_misma_fila_test}} y {{n:eda_h2_con_retardo_test}}); por haberlo usado aquí, en la evaluación final cuenta solo como comprobación secundaria. De ahí salen las {{n:pre_fisicas}} variables añadidas (el efecto esperado del aire de los dos pasos anteriores, su caudal y la superficie de la zona) y la pieza central de la política v2.

Tabla[hipotesis]: Las cinco hipótesis del análisis exploratorio y lo que dijeron los datos.
{anchos=7.6,7.4}
| Hipótesis | Resultado |
|---|---|
| 1. El exterior influye más en una zona con la climatizadora apagada | **Al revés:** influye más en marcha, porque parte del aire que impulsa viene de fuera |
| 2. En clima frío, el recalentamiento es lo que más mueve la temperatura | **Se sostiene**, pero solo al contar con el retardo del sensor |
| 3. Las zonas de un mismo edificio responden distinto al exterior | **Se sostiene:** justifica agruparlas (sección 5.1) |
| 4. El malestar se concentra en las primeras horas de ocupación | **Depende del control:** solo con una política que no oscila |
| 5. En clima caluroso, la política v1 deja menos zonas fuera de banda que la mejor referencia | **Se sostiene** |

## Preprocesamiento

La {{tab:preprocesado}} recoge las decisiones de preprocesamiento (notebook 05) y su motivo.

Tabla[preprocesado]: Decisiones de preprocesamiento y su motivo.
{anchos=4.6,10.4}
| Decisión | Motivo |
|---|---|
| **Duplicados e inconsistencias** | No hay filas repetidas (misma zona, episodio y paso: {{n:pre_duplicados}} casos). Cada fila se empareja con su paso siguiente dentro de la misma zona y del mismo episodio |
| **No imputar valores nulos** | Solo falta el objetivo de clasificación en la última hora de cada episodio (el {{n:pre_nulos_cls_pct}} de las filas de la muestra de desarrollo); esas filas se excluyen de la clasificación |
| **Mantener los valores extremos** | Son física del edificio (equipos que arrancan), no errores |
| **Orden y posición de la compuerta** | Se guardan las dos: difieren por el mínimo del 10 % para ventilar, no por error |
| **Escalar dentro del** ***pipeline*** | El escalado se ajusta solo con el entrenamiento de cada pliegue. Lo necesitan el modelo lineal y la red; los árboles, no |
| **Hora y día como seno y coseno** | Las 23 h y las 0 h tienen que quedar cerca |
| **Categóricas e identificadores** | Edificio, clima, política y zona no entran como variables: memorizarlos no sirve en un edificio nuevo. Las {{n:pre_binarias}} variables de estado ya valen 0 o 1, así que no queda nada que codificar |

## Validación, métricas y control de fugas

Toda la validación es **cruzada por grupos, dejando fuera un edificio cada vez**: cinco pliegues, uno por edificio de desarrollo. Mide lo que importa: el error en un edificio que el modelo no ha visto. De cada modelo damos la media, la desviación entre edificios y el error de entrenamiento, que delata el sobreajuste. Las métricas de cada tarea están en la {{tab:metricas}}, y cada una se da siempre junto a una referencia sencilla: un error solo dice algo comparado con no hacer nada.

Tabla[metricas]: Métricas elegidas para cada tarea.
{anchos=2.6,3.0,5.6,3.8}
| Tarea | Métrica principal | Por qué | De apoyo |
|---|---|---|---|
| **Regresión** | Error absoluto medio (MAE), en °C | Se lee en grados y unos pocos saltos bruscos no dominan la medida | RMSE y R² |
| **Clasificación** | F1 y área ROC | Las clases están equilibradas; el área no depende del umbral | *Recall*, precisión y F2 para fijar el umbral |
| **No supervisado** | Silueta | Mide la separación de los grupos sin necesidad de etiquetas | Índice de Rand ajustado entre dos métodos |
| **Control** | Puntuación del kit | Es la medida oficial: confort, energía y emisiones | Diferencia pareada con intervalo del 95 % por remuestreo |

Contra las fugas tomamos cuatro medidas. **Predecimos al principio de cada paso**, con sus órdenes ya decididas (o como candidatas) y antes de aplicarlas: solo entran variables conocidas en ese momento, así que retiramos las {{n:pre_posteriores}} que se miden durante el paso. Lo que se ajusta con datos (escalado, grupos de zonas) se ajusta dentro de cada pliegue. Los modelos, el umbral y las decisiones quedaron cerrados y registrados antes de abrir el test. Y un sello con la huella de los modelos impide cambiarlos después sin que se note.

Toda la aleatoriedad parte de la semilla 42 y los notebooks se guardan ejecutados de principio a fin. Todas las técnicas son del temario de la asignatura (unidades 2 a 6); la correspondencia, técnica por técnica, está en el README del repositorio.

## Cómo decide la política v2

La política v1 es un controlador por reglas: abre cada compuerta en proporción a lo lejos que está la zona de su banda. Oscila, porque no prevé el efecto de sus órdenes. La v2 lo corrige con un modelo térmico lineal de cada zona, entrenado con el dataset, que da la temperatura dentro de cinco minutos a partir del aire que recibe, de su inercia y del exterior. En cada paso, v2 estima la temperatura real contando con el retardo del sensor, prueba con el modelo las combinaciones posibles de cada climatizadora y aplica la de menor coste previsto. Es un control predictivo de un paso. Los coeficientes de cada zona los predice un modelo a partir de su superficie y su fachada. Comparamos cuatro alternativas con la misma validación por edificio y midiendo como se usa, con la ecuación despejada y solo con lo que se sabe antes del paso: suponer que nada cambia falla {{n:mt_nada_mae}} °C a cinco minutos; una misma ecuación para todas las zonas, {{n:mt_media_mae}}; la regresión lineal, {{n:mt_lineal_mae}}, y un bosque aleatorio, {{n:mt_bosque_mae}}. Elegimos la lineal: el bosque apenas mejora y sus coeficientes no se pueden leer. En el edificio reservado falla {{n:mt_test_mae}} °C. Fuera del horario de confort, v2 solo actúa ante temperaturas extremas; dentro, climatiza aunque no haya nadie, porque lee mal el número de ocupantes y siempre lo cree positivo (decisión D69). No lo corregimos, porque exigiría volver a simular, pero lo medimos: en el kit, los pasos de confort sin nadie son el {{n:ocu_vacios_pct}} y se llevan el {{n:ocu_coste_pct}} de su gasto. Una tercera versión, v3, intentó aprender a qué hora arrancar cada mañana y se descartó (sección 5.4).
