# Contrato de datos

Qué contiene el dataset, de dónde sale cada columna y qué reglas hay que respetar al usarlo.
Cualquier cambio aquí se avisa antes a todo el equipo.

## Cómo se genera

Se simulan 30 escenarios (6 edificios × 5 climas) con 8 políticas, 8640 pasos cada uno (30 días, un paso
cada 5 minutos): **240 episodios**. `generate_dataset.py` guarda la observación completa y la acción de cada
paso, y `build_tables.py` las convierte en tablas.

| Política | Qué es | Por qué está |
|---|---|---|
| `pid_water` | Mejor baseline del kit | Comportamiento bueno de referencia |
| `fixed_setpoint` | Consigna fija, sin modo ahorro | Otro régimen térmico |
| `all_off` | Todo apagado | Dinámica pasiva del edificio |
| `explorer` | `pid_water` con perturbaciones aleatorias de una hora | Separa el efecto de la acción del efecto del estado |
| `v1` | La política del equipo (`transfer`) | Lo que se quiere mejorar |
| `pid` | Baseline del kit | Otro controlador continuo; valida los datos |
| `bang_bang` | Baseline del kit, todo o nada | Acciones extremas |
| `explorer_v1` | v1 con perturbaciones, también en la marcha de las AHU | AHU encendidas sin necesidad o apagadas cuando hacían falta |

Cada escenario empieza un domingo a las 06:00 en una fecha distinta, repartidas por todo 2023. Dos
consecuencias:

- El **primer día nunca tiene horario de confort**. El mini-dataset solo contiene ese día: sirve para probar
  código, no para sacar conclusiones de confort.
- Cada combinación de edificio y clima se ve en **una sola época del año**. Comparar climas mezcla clima y
  estación.

## Regla de alineación

La fila del paso **t** reúne:

1. el **estado** `obs_t`, lo que se veía antes de decidir;
2. la **acción** `t`;
3. la **recompensa** y los datos del simulador de la fila t del tracker;
4. el **estado siguiente** `obs_{t+1}`, solo para los objetivos.

`timestamp` viene del tracker, que lo anota **al terminar** el paso: en la fila t es la hora de `obs_{t+1}`,
5 minutos después de `hour` y `dow`, que son de `obs_t`.

## Tabla A — `zona_paso.parquet`

Una fila por escenario, política, paso y zona. Tamaño: 111.628.800 filas (1,9 GB), de las que 12.441.600 son del test.
**No la cargues entera con pandas:** lee solo las columnas que necesites, por grupos de filas (cada uno es un
episodio), o usa la muestra.
Temperaturas en °C y posiciones en fracción de 0 a 1.

| Columna | Tipo | Fuente | Definición |
|---|---|---|---|
| `building`, `weather`, `station`, `policy` | category | episodio | `station` es la parte de `weather` antes de `_` |
| `episode_id` | category | episodio | `building/weather/policy` |
| `step` | int32 | — | t, desde 0 |
| `timestamp` | datetime64 | tracker t | hora al terminar el paso |
| `hour`, `dow` | int8 | obs_t | hora 0–23; día 0–6 |
| `is_weekday` | bool | obs_t | `dow < 5` |
| `comfort_now`, `comfort_soon` | int8 | obs_t | horario de confort ahora / dentro de una hora |
| `occupants` | float32 | obs_t | personas en el edificio |
| `outside_temp_c` | float32 | obs_t | temperatura exterior |
| `vav_id`, `ahu_id` | category | metadatos | caja de la zona y climatizadora que la sirve |
| `ahu_zone_count` | int16 | metadatos | zonas de esa climatizadora |
| `zone_temp_c` | float32 | obs_t | temperatura de la zona |
| `band_low_c`, `band_high_c` | float32 | obs_t | banda activa de la zona |
| `dist_to_band_c` | float32 | obs_t | > 0 por encima de la banda, < 0 por debajo, 0 dentro |
| `damper_obs_frac`, `reheat_obs_frac` | float32 | obs_t | posición real de compuerta y recalentamiento |
| `damper_cmd_frac`, `reheat_cmd_frac` | float32 | acción t | posición pedida |
| `ahu_on_cmd` | int8 | acción t | marcha de su climatizadora |
| `ahu_sat_cmd_c` | float32 | acción t | consigna de temperatura de impulsión |
| `ahu_pressure_cmd_frac` | float32 | acción t | presión, como fracción de 0–2000 Pa |
| `ahu_recirc_cmd_frac` | float32 | acción t | recirculación pedida |
| `hw_pump_cmd` | int8 | acción t | bomba de agua caliente |
| `hw_temp_cmd_c` | float32 | acción t | consigna de temperatura del agua |
| `ahu_supply_temp_c` | float32 | tracker t | temperatura de impulsión real |
| `zone_temp_next_c` | float32 | obs_{t+1} | temperatura de la zona en el paso siguiente |
| **`dT_next`** | float32 | obs_{t+1} − obs_t | **objetivo de regresión** |
| **`out_of_band_next_1h`** | Int8 | obs_{t+1…t+12} | **objetivo de clasificación:** 1 si la zona sale de su banda en algún paso de la hora siguiente |
| `valid_cls` | bool | — | `False` en las 12 últimas filas del episodio, donde el objetivo anterior es nulo |
| `split` | category | — | `test` si es `building_train_7`; si no, `trainval`. En los edificios nuevos, ver más abajo |
| `cv_group` | Int8 | — | el edificio dentro de `trainval`: 0–4 los del kit, 5–10 los nuevos; nulo en `test` |

## Tabla B — `edificio_paso.parquet`

Una fila por escenario, política y paso. Además de las columnas de contexto de la tabla A:

- `reward` y las 9 magnitudes del tracker: `agent_reward`, `productivity_reward`,
  `electricity_energy_cost`, `natural_gas_energy_cost`, `carbon_emitted`, `normalized_productivity_regret`,
  `normalized_energy_cost`, `normalized_carbon_emission` y `total_occupancy`. El décimo campo del tracker es
  el propio `timestamp`.
- Estado del edificio en obs_t: `mean_zone_temp_c`, `min_zone_temp_c`, `max_zone_temp_c`,
  `n_zones_out_of_band` y `worst_dist_to_band_c` (la desviación de mayor magnitud, con su signo).
- Acción t: `n_ahu_on`, `hw_pump_cmd` y `hw_temp_cmd_c`.

La recompensa se reconstruye así, con el *regret* negativo y los otros dos positivos:
`reward = 0,6 · normalized_productivity_regret − 0,2 · normalized_energy_cost − 0,2 · normalized_carbon_emission`.

## Tabla C — `zona_estatica.parquet`

Una fila por edificio y zona: `building`, `vav_id`, `room_id`, `ahu_id`, `ahu_zone_count`, `K`, `V`,
`num_floors`, `split` y la **firma térmica**, calculada solo con los episodios `all_off`:

| Columna | Definición |
|---|---|
| `passive_drift_c_per_h` | Cambio medio de temperatura por hora en los pasos sin ocupación |
| `passive_coupling` | Pendiente de `dT_next` frente a (exterior − zona) |
| `drift_std` | Desviación típica de `dT_next` |

En `data/sample/`, `zona_estatica.parquet` solo tiene dos edificios; `firma_termica.parquet` es la tabla completa, con las 323 zonas.

## Muestras listas para usar

Las crea `scripts/make_handoff.py` a partir del dataset completo, con los retardos ya calculados y proporcionales por episodio:
`data/sample/p4_trainval.parquet` (300.000 filas, sin el edificio de test) y `data/sample/p5_test.parquet` (100.000 filas, solo
de `building_train_7` y solo para la evaluación final). La de 1.000.000 de filas, `data/processed/trainval_sample.parquet`, la crea el notebook 05.

## Ampliación: edificios y climas nuevos

El bloque M4 simula 8 edificios creados con el generador del kit, con 4 climas cada uno, y 2 edificios del kit con el clima de
Minneapolis: 36 escenarios y 108 episodios de 30 días. Cada escenario tiene `pid_water`, v1 y una política exploradora (`explorer` o
`explorer_v1`). Las tablas tienen las mismas columnas y están en `data/processed/nuevos/` (42.042.240 filas en la tabla A).

| Muestra en git | Filas | Contenido |
|---|---|---|
| `data/sample/p4_edificios_nuevos.parquet` | 200.000 | Seis edificios nuevos, para entrenar |
| `data/sample/p5_edificios_nuevos.parquet` | 80.000 | **Solo evaluación final:** `building_0513`, `building_0521` y todo Minneapolis |

El reparto se fijó antes de simular. **Minneapolis es siempre de test**, aunque el edificio sea conocido. No hay firma térmica de estos
edificios, porque no se simularon apagados.

## Particiones

- **Test final: `building_train_7`.** Nadie lo usa para elegir modelos, variables ni parámetros. Sí se usó para comprobar las
  hipótesis H1, H2 y H4 del análisis exploratorio (D34), así que en la evaluación final es una comprobación secundaria (D71).
- **Test independiente:** `building_0513`, `building_0521` y todo Minneapolis. No intervienen en nada antes de la evaluación final.
- **Validación:** `GroupKFold(n_splits=5)` con `building` como grupo sobre los otros cinco edificios.

Se parte por edificio porque el objetivo es generalizar a edificios nuevos. Con una partición aleatoria de
filas, pasos casi idénticos del mismo edificio caerían en entrenamiento y en validación.

## Reglas contra la fuga de información

1. **Momento de predecir:** al principio del paso t, con las órdenes de t ya decididas (o como candidatas) y antes de
   aplicarlas. Las features solo usan lo que se conoce en ese momento.
2. Nunca son features: `building`, `weather`, `station`, `policy`, `episode_id`, `vav_id`, `ahu_id`,
   `timestamp`, `step`, `zone_temp_next_c`, los dos objetivos y `valid_cls`.
3. El escalado se ajusta **solo con el entrenamiento**, dentro de un `Pipeline`.
4. `ahu_supply_temp_c` y `supply_minus_zone_c` se miden al ejecutar el paso t. Sirven para el **modelo térmico**, que
   explica el paso, pero no se conocen al predecir: los modelos del notebook 08 no las usan (`modelos.POSTERIORES`, D68).
5. La firma térmica de la tabla C se obtiene simulando cada edificio apagado. Es válida como descripción del
   edificio, pero **no se tendría en un edificio nuevo** sin simularlo antes. Si se usa, hay que decirlo.

`src/sbue/features.py` aplica las reglas 1 y 2, y `src/sbue/modelos.preparar`, la 4.

## Cómo regenerar los datos

| Paso | Comando |
|---|---|
| Mini-dataset (en M1) | `python scripts/generate_dataset.py --mini` |
| Dataset completo (bloque M2) | `python scripts/run_block.py M2 --worker k --of N` |
| Tablas del mini | `python scripts/build_tables.py --raw data/raw_mini --out data/sample` |
| Tablas completas | `python scripts/build_tables.py --raw data/raw --out data/processed` |
| Episodios de los edificios nuevos (bloque M4) | `python scripts/run_block.py M4 --worker k --of N` |
| Tablas de los edificios nuevos | `python scripts/build_tables.py --raw data/raw_ext --out data/processed/nuevos` |
| Muestras para P4 y P5 | `python scripts/make_handoff.py` |
