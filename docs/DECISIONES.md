# Registro de decisiones

Cada decisión con su motivo. Las nuevas se añaden al final de su tabla, sin reescribir las anteriores. De D01 a
D38 son del 15/12/2026; de D39 a D50, del 16/12/2026; desde D51, del 18/12/2026.

## Planteamiento

| ID | Decisión | Motivo |
|---|---|---|
| D01 | No competir en Kaggle | Ver [REGISTRO_FECHAS](REGISTRO_FECHAS.md) |
| D02 | Reformular el control secuencial como ML clásico: regresión de `dT_next` y clasificación de `out_of_band_next_1h` | Permite aplicar lo que pide la rúbrica sobre datos simulados |
| D03 | `building_train_7` es el test final; validación con `GroupKFold` por edificio en los otros cinco | El objetivo es generalizar a edificios nuevos; partir por filas filtraría información |

## Datos

| ID | Decisión | Motivo |
|---|---|---|
| D04 | Episodios de 2016 pasos (7 días) — **sustituida por D24** | Incluyen fin de semana y mantienen el dataset manejable |
| D05 | Cinco políticas: `pid_water`, `fixed_setpoint`, `all_off`, `explorer` y `v1` — **ampliada por D25** | Con un solo controlador no se separaría el efecto de la acción del efecto del estado |
| D06 | Guardar en Parquet, con `pyarrow` como dependencia nueva | Conserva los tipos, comprime y lee por columnas |
| D07 | Las variables con escala sin verificar (`_raw`: caudales, presiones, velocidad de ventiladores…) no son features ni entran en las tablas | No se sabe a qué unidades físicas corresponden; siguen disponibles en `obs.npy` |
| D08 | Muestra de hasta 200.000 filas en `data/sample/` y de 1.000.000 para entrenar (`trainval_sample`) | La primera cabe en git; la segunda, en la memoria de un portátil |
| D09 | `trainval_sample` ya lleva calculados los retardos | No se pueden calcular después sobre filas muestreadas sueltas |
| D24 | Episodios de 8640 pasos (30 días) en M2 | Petición de Borja: el máximo de datos posible. Da cuatro semanas laborables por escenario y permite comparar con los totales publicados por el kit |
| D25 | Tres políticas más: `pid`, `bang_bang` y `explorer_v1` | Más variedad de acciones. `explorer_v1` perturba v1 e invierte a veces la marcha de las AHU, algo que ninguna otra hace |
| D28 | El simulador principal es el kit actual (1fb7560). v1 se compara con las baselines de M2, no con `baseline_returns.json` | Ese fichero es del kit del 13/10/2026 y no se regeneró tras tres cambios del simulador. Con aquel kit se reproducen 5 de 5 totales publicados (`results/metrics/version_kit.csv`); con el actual, no |
| D29 | El kit de octubre es un segundo simulador, solo para evaluar: v1 en los 30 escenarios y las 8 políticas en `building_train_7` | Mide si las conclusiones y los modelos aguantan un cambio de simulador. Sus datos no se mezclan con los de entrenamiento, porque la física es distinta |
| D30 | M4 añade 8 edificios del generador del kit y 18 climas sin usar | El EDA mostró dos límites: solo 5 edificios de entrenamiento, y cada edificio visto en una única época por ciudad |
| D31 | Test ampliado, fijado antes de simular: `building_0513`, `building_0521` y la ciudad de Minneapolis | Permite medir por separado edificio nuevo, clima nuevo y ambos a la vez |
| D32 | Dos muestras en git, `p4_trainval` y `p5_test`, con los retardos calculados | El dataset completo no cabe en git, y así P4 y P5 empiezan sin simular. El test va en un fichero aparte para no usarlo por error |
| D33 | Los ficheros de P4 y P5 llevan el efecto de la orden anterior (`aire_prev_c` y tres columnas más) | El sensor va un paso por detrás. Con esas columnas, la misma ridge pasa de 0,48 a 0,12 °C de error en validación |
| D34 | H1, H2 y H4 se repiten con el retardo, también en `building_train_7`, y se conserva la prueba original | La revisión se plantea con los datos ya vistos. Solo vale si sale en los dos grupos: H2 pasa a sostenerse; H1 y H4, no. Por eso ese edificio ya no es un test del todo independiente (D71) |
| D39 | Minneapolis es siempre de test, también en edificios conocidos | Se reservó antes de simular (D31). Si esas filas entraran en entrenamiento, dejaría de ser un clima desconocido |
| D40 | Dos muestras más en git: `p4_edificios_nuevos` y `p5_edificios_nuevos` | P4 pasa de 5 a 11 edificios para entrenar, y P5 puede medir con edificios y clima desconocidos, sin simular |
| D41 | H4 se repite con v2 y pasa a «depende del control» | Con v2, que no oscila, el malestar sí se concentra en las primeras horas (28 de 30 escenarios) |

## Política v2

| ID | Decisión | Motivo |
|---|---|---|
| D35 | v2 es una política aparte (`src/sbue/policy_v2.py`); v1 no se modifica | v1 ya está medida en 30 escenarios y es la referencia del equipo |
| D36 | El modelo térmico se entrena sin `building_train_7` y los parámetros se tantean con escenarios de entrenamiento | El edificio de test tiene que seguir sirviendo para medir v2 |
| D37 | Los resultados del gemelo no se presentan como resultados | Comparte ecuaciones con v2 y la favorece. La cifra válida es la del simulador (M5) |
| D38 | M6 compara cuatro variantes de v2 solo en los 25 escenarios de entrenamiento | Dice qué aporta cada pieza y evita elegir la variante mirando el test |
| D42 | Se mantiene v2 aunque `v2_ajustada` puntúe 0,0001 mejor | La diferencia no tiene efecto práctico y v2 es la que se ha medido en los 66 escenarios |
| D43 | La puntuación de v2 sale de nuestro registrador, no de `evaluate.py` | El evaluador no conoce v2, y añadirla obligaría a cambiar un fichero del kit. En los 30 escenarios de v1 los dos dan exactamente lo mismo |
| D49 | Se comprueba v2 con el evaluador oficial sin cambiar el kit (bloque M8) | Da la misma puntuación en los 30 escenarios, diferencia 0. Detalle en [VALIDACIONES_V2](v3/VALIDACIONES_V2.md) |
| D50 | El kit entra en el repositorio como un solo commit, y todo el trabajo está en `main` | Un único punto de partida para el equipo. Autoría y licencia del kit, en `NOTICE`, `LICENSE` y [REGISTRO_FECHAS](REGISTRO_FECHAS.md) |
| D44 | No se simula una variante que arranque antes con frío | En el gemelo empeora la media (0,0080 frente a 0,0078). Queda como ejemplo en el bloque M7 |

## Política v3 (16/12/2026)

| ID | Decisión | Motivo |
|---|---|---|
| D45 | **No se adopta v3. La política de la entrega es v2** | En el simulador mejora un 2,4 % en el kit, pero nada en los edificios nuevos (−0,1 %), que era la condición. Detalle en [RESULTADOS](v3/RESULTADOS.md) |
| D46 | Tampoco se adopta por separado ninguna de sus dos piezas | En los edificios nuevos, el mínimo nocturno de 279 K empeora un 0,4 % y el arranque aprendido mejora un 0,1 %, sin efecto demostrable |
| D47 | El test no se ha usado con v3 y el bloque M10 no se lanza | Solo tenía sentido si v3 se adoptaba. Así el test sigue sin tocar |
| D48 | No se prueban correcciones de v3 con los edificios nuevos | Ya se han visto sus resultados: ajustar con ellos les quitaría el valor como validación |

## Modelos de predicción y evaluación final (18/12/2026)

Cerradas **antes** de abrir los datos de test. Resultados en los notebooks [08](../notebooks/08_modelos.ipynb) y [09](../notebooks/09_evaluacion.ipynb).

| ID | Decisión | Motivo |
|---|---|---|
| D51 | Cinco modelos por objetivo (lineal, árbol, bosque, *gradient boosting* y red neuronal), con los mismos pliegues, variables y métricas | Comparar familias distintas en igualdad de condiciones. Todas están en el temario |
| D52 | Regla de elección, escrita antes de aplicarla: gana la mejor media en la validación por edificio; si un modelo más sencillo queda a menos de una desviación entre edificios o de un 5 %, gana el sencillo. Orden de sencillez: lineal, árbol, *gradient boosting*, bosque y red neuronal. Se aplica al error: MAE en regresión y 1 − área ROC en clasificación | Evita elegir a posteriori, y hace que el margen signifique lo mismo en los dos objetivos |
| D53 | Modelo final de los dos objetivos: *gradient boosting* ajustado (`models/p4_regresion.joblib` y `p4_clasificacion.joblib`) | Regresión: queda a 0,0035 °C de la red neuronal, que tiene la mejor media, dentro de su desviación entre edificios (0,0058), y es más sencillo. Clasificación: tiene la mejor media (área ROC de 0,9973) |
| D54 | Los modelos finales se entrenan con los cinco edificios del kit y los seis nuevos de desarrollo, con las muestras de `data/sample/` | Ver más edificios es lo que mejora la generalización. Pasar de 300.000 filas a un millón de los mismos edificios solo baja el error un 3,3 %, menos del 5 % fijado para usar las muestras ampliadas |
| D55 | Se guardan dos modelos secundarios, entrenados solo con los cinco edificios del kit (`p4_regresion_kit.joblib` y `p4_clasificacion_kit.joblib`) | No deciden nada. Sirven para medir en el test cuánto aporta ver más edificios |
| D56 | Umbral del clasificador: 0,17, el que maximiza F2 con las predicciones hechas fuera de pliegue. Se informa también con 0,50 | No avisar de una zona que se va a salir es peor que avisar de más |
| D57 | Ni el grupo ni la firma térmica de la zona son variables de los modelos finales, mejoren o no la validación | La firma se obtiene simulando el edificio apagado durante un mes: en un edificio real nuevo no se tendría |
| D58 | La evaluación final se informa por separado en cuatro casos: edificio de test del kit; edificio y clima nuevos; edificio nuevo con clima conocido; edificio conocido con clima nuevo. Siempre junto a la referencia sencilla | Permite saber qué cuesta más. Los errores de distintos casos no se comparan entre sí, porque la temperatura no cambia lo mismo en todos |
| D59 | Los ficheros de test se abren una sola vez, en la sección sellada del notebook 09, después de cerrar D51–D58. Antes de leerlos se guarda la huella (sha256) de los cuatro modelos en `results/metrics/09_sello.json` | Si un modelo cambiara después de ver el test, el notebook se detendría. `tests/test_planb_datos.py` comprueba que ningún otro código lee esos ficheros. Tras D68 el test se abrió una segunda vez, de forma declarada |
| D60 | La validación anidada usa la mitad de los episodios de cada edificio | Su estimación previa pasaba de 12 minutos. La regla estaba escrita en el notebook antes de ejecutarla, y el error exterior se compara con los mismos datos |
| D61 | El número de grupos de zonas es el de mayor silueta; se muestra también el resultado con tres grupos | Regla fijada antes de agrupar. Tres grupos es el valor con el que se había probado antes |
| D62 | El informe se escribe en Markdown y cada cifra es un marcador que se sustituye por el valor de `results/metrics/informe_numeros.json` | Ninguna cifra se copia a mano: el PDF no puede decir algo distinto de los resultados |
| D63 | El generador del informe usa un entorno aparte (`.venv-informe`, con `python-docx`, `pypdf` y `pypdfium2`) | Son herramientas para maquetar, no dependencias del proyecto: `requirements.txt` no cambia |
| D64 | El informe se monta sobre la plantilla de la universidad (portada, cabecera, pie y estilos), con márgenes superior e inferior de 3,5 y 2,5 cm | Mismo aspecto que piden; con los márgenes de la plantilla el contenido pasaba de 11 páginas |
| D65 | Seis figuras del informe se dibujan otra vez, con las mismas cifras, al tamaño de la página (`scripts/planb/figuras_informe.py`); las dos del test salen del notebook 09 | Las figuras de los notebooks, reducidas, quedaban con letras de menos de 7 puntos |
| D66 | Después de la evaluación final, el notebook 09 se ha vuelto a ejecutar para corregir textos de lectura y el tamaño de dos figuras. No se ha cambiado ningún modelo, umbral ni decisión | El sello de `09_sello.json` (18/12/2026, 10:38) se comprueba en cada ejecución y las tablas de resultados no han cambiado. D59 se refiere a que el test solo se lee en esa parte del notebook y solo para medir |
| D67 | Hay una segunda versión del informe, compacta (`_V2`), de 12 páginas contando portada, índice y bibliografía. La versión normal se conserva | El enunciado pide un PDF de unas 8 a 12 páginas y la versión normal tiene 15 en total (11 de contenido). La compacta no quita nada: usa letra de 10 puntos, márgenes de 2,5 cm, ficha e índice en una página y bibliografía a continuación del texto. Añade lo que el enunciado nombra y no estaba dicho de forma explícita: las cinco hipótesis, duplicados, variables categóricas, métricas elegidas, espacio de búsqueda, deriva y el modelo térmico de v2 |

## Revisión del 22/12/2026

Una revisión externa del trabajo encontró cuatro problemas de fondo. Estas decisiones se escribieron **antes** de volver a entrenar y de volver
a abrir el test. Los resultados de la primera versión se guardan en [`results/metrics/anterior/`](../results/metrics/anterior/README.md).

| ID | Decisión | Motivo |
|---|---|---|
| D68 | **Momento de predecir:** al principio del paso t, con las órdenes de t ya decididas (o como candidatas que se quieren probar) y antes de aplicarlas. Salen de los modelos `ahu_supply_temp_c` y `supply_minus_zone_c`, que se miden mientras se ejecuta el paso (`src/sbue/modelos.py`, `POSTERIORES`). Se repite todo el notebook 08 con las mismas reglas (D51, D52, D54, D56 y D60) y se aceptan los modelos y el umbral que salgan, sean mejores o peores. Después se abre el test **una segunda vez**, con un sello nuevo; el de la primera apertura queda en `results/metrics/anterior/09_sello.json` y el informe da las dos cifras | `CONTRATO_DATOS.md` ya decía que esas dos variables no se conocen al decidir, pero los modelos las usaban. En desarrollo apenas pesan (la revisión midió 0,04130 → 0,04132 °C de MAE), así que se espera poco cambio. Volver a abrir el test es un coste: se declara en lugar de ocultarlo. El notebook 08 mide además qué pasa sin las órdenes del paso (predecir antes de decidir) |
| D69 | v2 y v3 leen `num_occupants` como si estuviera normalizado (`occ·126+125 > 0,5`), pero el kit lo da en personas (X03), así que «hay gente» es siempre cierto. En horario de confort climatizan aunque no haya nadie: siguen el horario, no la ocupación. **No se corrige:** el código se deja como se evaluó, con un comentario, y se mide lo que cuesta (`scripts/energia_politicas.py`) | Corregirlo exige volver a simular los 30 escenarios. En el kit, el 5,0 % de los pasos de confort no tienen a nadie (27 días, festivos) y en ellos v2 gasta el 4,0 % de su coste: es lo máximo que ahorraría la regla corregida. No cambia ninguna conclusión |
| D70 | El error del modelo térmico de v2 se mide de forma prospectiva, con la ecuación despejada (`termico.siguiente`), con los mismos pliegues por edificio y las mismas políticas, y con la escala de los coeficientes calculada dentro de cada pliegue (`scripts/evaluar_termico.py`) | `train_thermal.py` medía el residuo de la ecuación implícita, que usa la temperatura del final del paso. El error prospectivo es ese residuo dividido entre 1 + k·G, así que la cifra anterior era conservadora. `models/termico_v2.json` no cambia |
| D71 | `building_train_7` deja de presentarse como test independiente: se usó para comprobar H1, H2 y H4 en el análisis exploratorio (D34). La evaluación independiente es la de los dos edificios nuevos y Minneapolis, que no intervinieron en nada; el edificio 7 queda como **comprobación secundaria** | El README y el informe decían que el test solo se usó en la evaluación final, y no es exacto. Nunca se usó para elegir modelos, variables ni parámetros, pero sí para confirmar hipótesis |
| D72 | La energía de las políticas se da también en unidades físicas: dólares, kWh y kg de carbono, a partir del coste por paso y las tarifas del propio kit (`scripts/energia_politicas.py`) | La puntuación solo da la parte normalizada y ponderada del coste, que no es un porcentaje de energía |
| D73 | `registry.archivo_kit` funciona sin `.git`: descarga el kit en un repositorio temporal que se borra al acabar | Desde el ZIP de la entrega, `check_kit_version.py --solo-preparar` fallaba |

## Política v1

| ID | Decisión | Motivo |
|---|---|---|
| D10 | Banda nocturna asimétrica: se deja enfriar el edificio, pero no calentarse por encima del tope de confort | Recuperar por la mañana un edificio caliente sale caro y la penalización es cuadrática |
| D11 | El original se conserva en `transfer_policy_original.py` | No se borra nada del kit |

## Entorno y ejecución

| ID | Decisión | Motivo |
|---|---|---|
| D12 | Las simulaciones se reparten en N terminales, con los trabajos más largos primero (LPT) | El simulador usa un hilo por proceso; así se aprovechan los núcleos y el reparto es siempre el mismo |
| D13 | N depende de la RAM libre: 5 en M1 | Evita que el PC se quede sin memoria |
| D26 | N = 8 desde M2, un proceso por núcleo físico | Borja autoriza usar más recursos; M1 midió 0,73 GB por proceso |
| D14 | `psutil` fijado en `requirements.txt` | Lo usan `plan_recursos.py` y `run_block.py` |
| D15 | `conftest.py` añade `src/` a `sys.path` | Evita modificar el `pyproject.toml` del kit |
| D16 | Entorno creado con el Python 3.12.11 de miniforge | En este PC, el lanzador `py` solo tiene 3.13 |
| D17 | Los comandos llaman al Python del entorno por su ruta | Funcionan sin activar el entorno en cada terminal |
| D18 | Excepciones añadidas a `.gitignore` para `results/` y `results/env/` | El `.gitignore` del kit los excluía y son parte de la entrega |
| D19 | Salida de los scripts en UTF-8 | La consola de Windows fallaba con algunos caracteres |
| D20 | La prueba rápida solo cuenta como hecha si es del día | Obliga a comprobar el entorno otra vez al relanzar M1 otro día |

## Cambios respecto al plan

| ID | Decisión | Motivo |
|---|---|---|
| D21 | `jobs.py` se adelantó a T03 y `registry.py` a T06 | Los necesitaban el plan de recursos y los scripts de simulación |
| D22 | T11, T12 y el notebook de entrega se hicieron antes de anunciar M1 | M1-28, M1-29 y M1-30 los ejecutan |
| D27 | M2 mide la sensibilidad de v1 al redondeo (`check_sensitivity.py`) | Comprobar la causa de las diferencias entre máquinas en lugar de suponerla |
| D23 | Ficheros no previstos: `src/sbue/viz.py`, `test_explorer.py`, `test_registry.py` y `test_features.py` | Estilo común de las figuras y más cobertura de pruebas |

## Discrepancias encontradas en el kit

Leídas en el código. Ninguna ha obligado a modificarlo.

| ID | Qué se esperaba | Qué ocurre | Qué se ha hecho |
|---|---|---|---|
| X01 | `timestamp` del tracker es la hora al empezar el paso | Es la hora **al terminar** | `hour` y `dow` salen de la observación; avisado en [CONTRATO_DATOS](CONTRATO_DATOS.md) |
| X02 | La hora se recupera directamente de seno y coseno | A las 7:00 y a las 11:00 exactas sale una hora menos, por redondeo de `float32` | `ObsMap` suma un margen de 1e-4 |
| X03 | La ocupación se normaliza con la constante 125 | El kit asigna la constante a un atributo que no se usa, así que `num_occupants` es el número de personas | Se usa como recuento |
| X04 | `reward_components` tiene 10 magnitudes | Son 9 y el `timestamp` | Recogido en el contrato de datos |
| X05 | `building_train_8` tiene 271 observaciones, según el README del kit | La cifra verificada es 283 | Se usa 283; M1-03 lo vuelve a comprobar |

## Diferencias numéricas entre máquinas

Hasta 1e-4 se considera igual; hasta 5e-3, diferencia de plataforma, que se anota aquí; por encima, fallo.

Bloque M1, media de recompensa por paso con 2016 pasos:

| Escenario | Política | Referencia | PC de Borja | Diferencia | Veredicto |
|---|---|---|---|---|---|
| building_train_8/phoenix_4 | v1 | −0,05844 | −0,05846 | 2,4e-05 | OK |
| building_train_1/fairbanks_1 | v1 | −0,23948 | −0,24389 | **4,4e-03** | OK plataforma |
| building_train_4/denver_2 | v1 | −0,03694 | −0,03756 | 6,2e-04 | OK plataforma |
| building_train_2/singapore_1 | v1 | −0,02358 | −0,02358 | 3,3e-06 | OK |
| building_train_8/phoenix_4 | `pid_water` | −0,14179 | −0,14179 | 4,5e-06 | OK |
| building_train_1/fairbanks_1 | `pid_water` | −0,37867 | −0,37867 | 4,1e-06 | OK |

La de Fairbanks está cerca del límite. El código de v1 se ha revisado línea a línea contra su especificación y
coincide. Hipótesis: v1 decide encender o apagar justo en el borde de la banda y amplifica el redondeo. **Sin
confirmar:** en M2, un ruido de cinco millonésimas de kelvin mueve v1 en 1,3e-3 en Fairbanks y 2,7e-3 en Denver, el mismo orden
pero menos que la diferencia. `pid_water` también conmuta a menudo (156 cambios de marcha en un día en Phoenix, frente a
106 de v1) y aun así coincide, así que conmutar no basta como explicación.
