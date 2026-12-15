# Variables: observaciones, acciones y metadatos

Para quien no conozca el simulador. Las tablas completas, generadas leyendo los edificios, están en
`results/metrics/variables_observacion.csv`, `variables_accion.csv` y `edificios.csv`.

## Las tres piezas

- **Observación:** lo que la política ve cada 5 minutos. Es un vector de números: temperaturas, consignas,
  posiciones de válvulas, hora y ocupación.
- **Acción:** lo que la política decide: encender o apagar equipos y fijar consignas.
- **Metadatos:** la ficha del edificio. Se entrega una vez, al principio, y dice qué significa cada
  posición de la observación y de la acción.

El aire lo preparan las **climatizadoras (AHU)**. Cada una sirve a varias **zonas**, y cada zona tiene una
**caja VAV** con una compuerta (cuánto aire entra) y una válvula de recalentamiento (cuánto se calienta).

## Tamaños por edificio

K = climatizadoras, V = zonas. Comprobado en los seis edificios (bloque M1).

| Edificio | K | V | Observaciones | Acciones continuas (3K+2+2V) | Discretas (K+1) |
|---|---|---|---|---|---|
| building_train_1 | 4 | 39 | 352 | 92 | 5 |
| building_train_2 | 9 | 85 | 703 | 199 | 10 |
| building_train_4 | 6 | 54 | 472 | 128 | 7 |
| building_train_5 | 8 | 79 | 652 | 184 | 9 |
| building_train_7 | 4 | 36 | 334 | 86 | 5 |
| building_train_8 | 3 | 30 | 283 | 71 | 4 |

Los seis comparten horario de confort (de 6 a 19 h), banda de confort (294–297 K, es decir, 20,9–23,9 °C) y banda
de ahorro (289–298 K). Cambian el tamaño y el número de plantas.

La documentación del kit dice 271 observaciones para building_train_8; el valor comprobado es 283.

## Observaciones

`meta["observation_field_names"]` da el nombre de cada posición. No hay nombre de clima, mes ni edificio.

| Campo | Nivel | Escala en la observación | Unidades físicas |
|---|---|---|---|
| `VAV_<n>_zone_air_temperature_sensor` | zona | **normalizada** | K = x·5 + 295 |
| `VAV_<n>_zone_air_heating_temperature_setpoint_sensor` | zona | K sin normalizar | límite inferior de la banda activa |
| `VAV_<n>_zone_air_cooling_temperature_setpoint_sensor` | zona | K sin normalizar | límite superior de la banda activa |
| `VAV_<n>_supply_air_damper_percentage_command` | zona | normalizada [-1, 1] | fracción = (x+1)/2 |
| `VAV_<n>_reheat_valve_percentage_command` | zona | normalizada [-1, 1] | fracción = (x+1)/2 |
| `VAV_<n>_supply_air_flowrate_setpoint` | zona | sin verificar | — |
| `ahs_ahu_<k>_outside_air_temperature_sensor` | AHU | K sin normalizar | igual en todas; se usa la de `ahu_1` |
| `ahs_ahu_<k>_supply_air_temperature_sensor` y `_setpoint` | AHU | K sin normalizar | — |
| `ahs_ahu_<k>_recirculation_percentage_command` | AHU | fracción sin normalizar | 0,7 es el tope |
| Resto de campos `ahs_ahu_<k>_…` (presión, caudal, ventiladores, peticiones) | AHU | sin verificar | — |
| `hws_supply_water_temperature_sensor` y `_setpoint` | agua caliente | K sin normalizar | ≈ 310–350 K |
| Resto de campos `hws_…` | agua caliente | sin verificar | — |
| `hod_sin_000…011`, `hod_cos_000…011` | tiempo | seno y coseno | hora = floor(24·θ/2π) |
| `dow_sin_000…011`, `dow_cos_000…011` | tiempo | seno y coseno | día = floor(7·θ/2π); 0–4 laborable |
| `comfort_mode_now`, `comfort_mode_soon` | edificio | 0/1 | horario de confort ahora / dentro de una hora |
| `num_occupants` | edificio | recuento | personas |

θ = atan2(seno, coseno) con el primer par (`_000`), llevado a [0, 2π).

Los campos «sin verificar» se conservan en `obs.npy`, pero no entran en las tablas ni en las features.

## Acciones

La parte continua va en [-1, 1] y se convierte con `nativo = mín + (x + 1)/2 · (máx − mín)`.

| Acción | Nivel | Rango físico | Dónde está su índice |
|---|---|---|---|
| Temperatura de impulsión | AHU | 285–305 K | `meta["temp_indices"]` |
| Presión estática | AHU | 0–2000 Pa | `meta["pressure_indices"][:K]` |
| Recirculación | AHU | 0–1 | `meta["recirculation_indices"]` |
| Temperatura del agua caliente | edificio | 310–350 K | `meta["water_indices"][0]` |
| Presión diferencial del agua | edificio | 0–20 | `meta["pressure_indices"][K]` |
| Compuerta | zona | 0–1 | `meta["zone_action_indices"][vav]` |
| Válvula de recalentamiento | zona | 0–1 | `meta["zone_action_indices"][vav]` |
| Marcha de cada AHU (0/1) | AHU | — | posiciones 0…K−1 de la parte discreta |
| Bomba de agua caliente (0/1) | edificio | — | posición K de la parte discreta |

El simulador impone tres suelos de ventilación: presión mínima de 200 Pa con la AHU en marcha, recirculación
máxima del 70 % y compuerta mínima del 10 %. Pedir menos no es un error: se aplica el suelo.

## Cómo saber qué zona corresponde a cada equipo sin asumir tamaños fijos

`meta["ahu_zone_assignments"]` dice qué salas sirve cada AHU (`"ahu_1": ["room_1", …]`), y la sala `room_n`
tiene la caja `VAV_n`. La clase `ObsMap` (`src/sbue/obsmap.py`) lo resuelve por nombre:

```python
from sbue.kitenv import load_scenario
from sbue.obsmap import ObsMap

env, tracker, meta = load_scenario("building_train_8", "atlanta_1")
om = ObsMap(meta)
tracker.reset()
temperaturas = om.zone_temps_K(tracker.last_obs)      # en el orden de om.zones
for zona, t in zip(om.zones, temperaturas):
    print(zona.vav_id, "←", zona.ahu_id, f"{t - 273.15:.1f} °C",
          "compuerta en la posición", zona.act_damper)
```

El mismo mapa, ya calculado, está en `results/metrics/zona_equipo_<edificio>.csv`.

## Trampas

1. **El vector continuo está entrelazado**: `[temp_0, presión_0, recirc_0, temp_1, …]`. Con posiciones
   escritas a mano se acaba moviendo el equipo equivocado sin que salte ningún error.
2. **`pressure_indices` tiene K+1 elementos.** El último no es de ninguna AHU: es la presión del agua.
3. **La acción 0 no es apagar.** Es la mitad de cada rango. Para cerrar o bajar al mínimo hay que escribir −1.
4. **La temperatura de zona está normalizada y las consignas no.** Compararlas sin convertir no da error,
   da un control absurdo.
5. **El orden de las zonas es alfabético:** VAV_1, VAV_10, VAV_11… Se une siempre por nombre, no por posición.
6. **La hora en punto puede salir una hora antes** por el redondeo de float32 (ocurre a las 7:00 y a las
   11:00 con la fórmula directa). `ObsMap.hour` añade un margen mínimo para evitarlo.
