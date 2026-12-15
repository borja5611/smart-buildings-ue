# Registro de decisiones

Cada decisión con su motivo. Las nuevas se añaden al final de su tabla, sin reescribir las anteriores. Todas
las de esta versión son del 15/12/2026.

## Planteamiento

| ID | Decisión | Motivo |
|---|---|---|
| D01 | No competir en Kaggle | Ver [REGISTRO_FECHAS](REGISTRO_FECHAS.md) |
| D02 | Reformular el control secuencial como ML clásico: regresión de `dT_next` y clasificación de `out_of_band_next_1h` | Permite aplicar lo que pide la rúbrica sobre datos simulados |
| D03 | `building_train_7` es el test final; validación con `GroupKFold` por edificio en los otros cinco | El objetivo es generalizar a edificios nuevos; partir por filas filtraría información |

## Datos

| ID | Decisión | Motivo |
|---|---|---|
| D04 | Episodios de 2016 pasos (7 días) | Incluyen fin de semana y mantienen el dataset manejable |
| D05 | Cinco políticas: `pid_water`, `fixed_setpoint`, `all_off`, `explorer` y `v1` | Con un solo controlador no se separaría el efecto de la acción del efecto del estado |
| D06 | Guardar en Parquet, con `pyarrow` como dependencia nueva | Conserva los tipos, comprime y lee por columnas |
| D07 | Las variables con escala sin verificar (`_raw`: caudales, presiones, velocidad de ventiladores…) no son features ni entran en las tablas | No se sabe a qué unidades físicas corresponden; siguen disponibles en `obs.npy` |
| D08 | Muestra de hasta 200.000 filas en `data/sample/` y de 1.000.000 para entrenar (`trainval_sample`) | La primera cabe en git; la segunda, en la memoria de un portátil |
| D09 | `trainval_sample` ya lleva calculados los retardos | No se pueden calcular después sobre filas muestreadas sueltas |

## Política v1

| ID | Decisión | Motivo |
|---|---|---|
| D10 | Banda nocturna asimétrica: se deja enfriar el edificio, pero no calentarse por encima del tope de confort | Recuperar por la mañana un edificio caliente sale caro y la penalización es cuadrática |
| D11 | El original se conserva en `transfer_policy_original.py` | No se borra nada del kit |

## Entorno y ejecución

| ID | Decisión | Motivo |
|---|---|---|
| D12 | Las simulaciones se reparten en N terminales, con los trabajos más largos primero (LPT) | El simulador usa un hilo por proceso; así se aprovechan los núcleos y el reparto es siempre el mismo |
| D13 | N depende de la RAM libre: 5 en la última medida; 7 necesita 15 GB libres | Evita que el PC se quede sin memoria |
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

Pendiente de M1. Hasta 1e-4 se considera igual; hasta 5e-3, diferencia de plataforma, que se anota aquí; por
encima, fallo.
