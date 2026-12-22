# Introducción y contexto del problema

Climatizar un edificio de oficinas cuesta energía y emisiones, y hacerlo mal deja incómodas a las personas que trabajan en él. Gobernarlo bien es difícil: hay que equilibrar confort, gasto y CO₂, y el edificio tarda en responder.

Partimos de la *Smart Buildings Competition* (NeurIPS 2026) y de su kit público, que simula edificios con climas distintos. Cada cinco minutos, un controlador, al que llamamos *política*, observa el edificio y decide qué equipos encender y con qué intensidad. La puntuación de un episodio de 30 días ({{n:ctx_pasos_episodio}} pasos) es la penalización media por paso: falta de confort (peso 0,6), coste de la energía (0,2) y emisiones (0,2). **Menor es mejor.**

De la competición tomamos solo la idea: no enviamos nada a Kaggle. A cambio, recorremos un proyecto completo con datos propios: simulamos {{n:ds_edificios_total}} edificios con {{n:ds_politicas}} políticas, construimos el dataset, comparamos modelos y diseñamos tres políticas de control.

**Tipo de problema.** El problema original es de control secuencial: un proceso de decisión de Markov, con un estado (lo que miden los sensores), una acción (las órdenes a los equipos) y una recompensa (la penalización). Lo abordamos con cuatro tareas:

- **Regresión:** predecir cuánto cambiará la temperatura de una zona en los cinco minutos siguientes.
- **Clasificación:** predecir si una zona saldrá de su banda de confort durante la hora siguiente.
- **No supervisado:** agrupar las zonas por su comportamiento térmico y detectar las anómalas.
- **Control:** elegir la acción de cada paso con un modelo térmico entrenado (política v2).

**Suposiciones y riesgos.** Suponemos que el simulador es determinista, y lo comprobamos. Había tres riesgos. Con datos de un solo controlador no se separa el efecto de la acción del efecto del estado: usamos ocho políticas, dos con perturbaciones al azar. Las fugas de información darían resultados optimistas: partimos por edificio completo, usamos solo lo que se sabe al predecir y reservamos datos de test con los que no se elige nada. Y una mejora puede ser fruto del azar: comparamos con referencias sencillas y con intervalos de confianza.

El hilo del informe es un hallazgo del análisis de datos, el retardo del sensor, que explica por qué los modelos predicen bien y por qué la política v2 gana. La {{tab:resumen}} adelanta los resultados.

Tabla[resumen]: Resumen del trabajo y de sus resultados.
{anchos=3.2,11.8}
| Elemento | Resultado |
|---|---|
| **Datos** | {{n:ds_edificios_total}} edificios simulados con {{n:ds_politicas}} políticas: {{n:ds_episodios_kit}} episodios de 30 días en los del kit y {{n:ds_episodios_nuevos}} en los nuevos |
| **Regresión** | {{n:final_reg_nombre_mayus}}: error de {{n:test_nuevo_reg_final_mae}} °C con edificios y clima nuevos; la referencia, {{n:test_nuevo_reg_nada_mae}} °C |
| **Clasificación** | {{n:final_cls_nombre_mayus}}: F1 de {{n:test_nuevo_cls_final_f1}} en el mismo test ({{n:test_alarma_ind_dentro_f1}} en las zonas que aún están en su banda); la persistencia, {{n:test_nuevo_cls_pers_f1}} |
| **No supervisado** | {{n:clu_k}} grupos de zonas (silueta de {{n:clu_silueta}}) y {{n:ano_n}} zonas singulares (el 3 % más raro) |
| **Control** | La política v2 baja la puntuación de {{n:ctrl_kit_pidwater_media}} a {{n:ctrl_kit_v2_media}} y gana en {{n:ctrl_kit_v2_vs_pidwater_gana}} de {{n:ctrl_kit_n}} escenarios, con un {{n:en_usd_ahorro_pct}} menos de coste en dólares |
| **Repositorio** | {{equipo:repositorio}} |
