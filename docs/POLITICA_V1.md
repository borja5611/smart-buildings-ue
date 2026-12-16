# Política v1: control por reglas

**Versión de una página: [POLITICA_V1_RESUMEN](POLITICA_V1_RESUMEN.md).**

Código: `smart_buildings/baselines/transfer_policy.py` (rol P3). Su sucesora, [v2](POLITICA_V2_RESUMEN.md), la mejora con un modelo entrenado.

## Objetivo

Mantener cada zona dentro de su banda de temperatura gastando lo mínimo, con reglas que se puedan explicar y
que sirvan para un edificio de cualquier tamaño.

## Reglas

1. **¿Qué banda toca?** Si es horario de confort **o lo va a ser pronto** (`comfort_mode_now` o
   `comfort_mode_soon`), cada zona debe estar en la banda de confort del edificio. Si no, cada zona usa su
   propia banda activa (sus consignas observadas de calefacción y refrigeración), con una excepción: el límite
   superior nunca pasa del límite superior de confort. De noche se deja enfriar el edificio para ahorrar, pero
   no se le deja calentar, porque recuperar un edificio caliente por la mañana sale muy caro y la penalización
   crece de forma cuadrática.
2. **Error de cada zona:** cuánto está por encima de su límite superior (positivo), por debajo del inferior
   (negativo) o 0 si está dentro.
3. **Cada zona decide su caja (VAV):** la compuerta se abre en proporción al error (0 % sin error, 100 % a 2 K
   de error; el simulador garantiza el 10 % mínimo). La válvula de recalentamiento se abre del todo si la zona
   está fría y se cierra si no.
4. **Cada climatizadora (AHU) mira sus zonas:** si todas están en banda (técnicamente: media de errores
   exactamente 0 y ninguna zona a más de 1 K), se apaga (temperatura y presión al mínimo, recirculación al
   máximo). Si alguna está fuera, se enciende. La intensidad sale de la **media** de los errores de sus zonas
   (si la media es exactamente 0, del error de mayor magnitud): aire más frío y más presión cuanto más calor
   sobra, y aire sin enfriar si sobra frío. Esfuerzo máximo a 2 K. Recirculación siempre al máximo permitido
   (70 %).
5. **Agua caliente:** la bomba funciona si alguna zona necesita calor o alguna AHU está en marcha. La
   temperatura del agua sube con la mayor falta de calor (máximo a 2 K de falta). La presión del agua va al
   máximo si la bomba funciona.
6. **En banda no se hace nada innecesario:** sin consumo de climatizadora ni de agua cuando todo está dentro.

## De la observación a la decisión

| Variable observada | Significado | Decisión en v1 |
|---|---|---|
| `VAV_n_zone_air_temperature_sensor` | Temperatura de la zona | Error de la zona: mueve compuerta, recalentamiento, AHU y agua |
| `VAV_n_zone_air_heating_temperature_setpoint_sensor` | Límite inferior de su banda activa | Límite inferior fuera del horario de confort |
| `VAV_n_zone_air_cooling_temperature_setpoint_sensor` | Límite superior de su banda activa | Límite superior fuera del horario de confort, con el tope de confort |
| `comfort_mode_now` | Es horario de confort | Usa la banda de confort |
| `comfort_mode_soon` | Lo será dentro de una hora | Usa ya la banda de confort: prepara el edificio |
| `num_occupants` | Personas en el edificio | **No se usa.** Solo hay un total por edificio, no dice qué zona está ocupada, y el horario ya aporta casi la misma información |
| `ahs_ahu_1_outside_air_temperature_sensor` | Temperatura exterior | **No se usa.** La AHU solo enfría y la recirculación va siempre al máximo. Mejora para P4: un economizador que enfríe con aire exterior cuando está más frío que el edificio |
| `VAV_n_supply_air_damper_percentage_command` | Posición real de la compuerta | **No se usa.** La orden depende solo del error, no de la posición anterior |
| `VAV_n_reheat_valve_percentage_command` | Posición real del recalentamiento | **No se usa**, por el mismo motivo |

## Parámetros

| Parámetro | Valor | Por qué |
|---|---|---|
| `ZONE_FULL_K` | 2 K | Compuerta a tope a 2 K de error, muy por debajo de los 5 K donde la penalización pasa a ser cuadrática |
| `AHU_FULL_K` | 2 K | Igual que la zona, para que las dos capas saturen a la vez. Es también el punto de saturación del `pid` del kit |
| `WATER_FULL_K` | 2 K | Agua al máximo solo si alguna zona lo necesita de verdad |
| Banda nocturna asimétrica | inferior: consigna de la zona; superior: el menor entre su consigna y el tope de confort | Enfriarse de noche ahorra; calentarse obliga a recuperar con el edificio ya ocupado |

## Cómo ejecutarla

```
python -m smart_buildings.evaluate --policies transfer --buildings building_train_8 --weathers phoenix_4 --steps 2016
python scripts/short_compare.py --scenario building_train_8/phoenix_4 --policy transfer --steps 2016
python -m pytest -m "not sim" tests/test_policy_v1.py
```

## Resultados con 8640 pasos (30 días, 30 escenarios)

Menor es mejor. Todas las políticas con el mismo simulador. El evaluador oficial del kit (bloque M3) da para v1 exactamente la misma cifra en los 30 escenarios.

| Estación | v1 | `pid_water` | `fixed_setpoint` | `pid` |
|---|---|---|---|---|
| Atlanta | 0,0473 | **0,0303** | 0,0312 | 0,0506 |
| Denver | 0,0528 | **0,0376** | 0,0721 | 0,0532 |
| Fairbanks | 0,0773 | 0,1011 | 0,0772 | **0,0765** |
| Phoenix | **0,0575** | 0,0756 | 0,1239 | 0,0957 |
| Singapur | **0,0307** | 0,0448 | 0,0311 | 0,0774 |
| **Media** | **0,0531** | 0,0579 | 0,0671 | 0,0707 |
| Peor escenario | **0,1736** | 0,3018 | 0,2126 | 0,1876 |

La diferencia media con `pid_water` es de −0,0048, con un intervalo del 95 % de −0,019 a +0,008. Contiene el cero, así que
**no se puede afirmar que v1 sea mejor**. Sin `fairbanks_1` la diferencia baja a −0,0005.

### Dónde gana y dónde pierde

| Edificio | v1 | `pid_water` |
|---|---|---|
| building_train_1 | **0,0682** | 0,1027 |
| building_train_2 | 0,0523 | **0,0493** |
| building_train_4 | **0,0263** | 0,0363 |
| building_train_5 | 0,0478 | **0,0408** |
| building_train_7 (test) | 0,0583 | **0,0429** |
| building_train_8 | **0,0658** | 0,0753 |

- **Pierde en Atlanta y Denver por gasto.** Consume entre dos y cinco veces más energía y carbono, con un confort parecido.
- **En el edificio de test pierde en los cinco climas.**
- **En los edificios y climas nuevos (M4) sí gana:** 0,0384 frente a 0,0506 en 36 escenarios, con un intervalo de −0,019 a −0,006.

La puntuación por escenario está en `results/metrics/v1_vs_baselines.csv`.

## Resultados con 2016 pasos (7 días)

Media de recompensa por paso; más cerca de 0 es mejor. **No son comparables con la puntuación de episodios
completos de 8640 pasos.** Los valores de referencia se midieron en otra máquina.

| Escenario | v1 (referencia) | `pid_water` (referencia) | v1 (PC de Borja) | `pid_water` (PC de Borja) |
|---|---|---|---|---|
| building_train_8/phoenix_4 | **−0,05844** | −0,14179 | **−0,05846** | −0,14179 |
| building_train_1/fairbanks_1 | **−0,23948** | −0,37867 | **−0,24389** | −0,37867 |
| building_train_4/denver_2 | **−0,03694** | −0,04885 | **−0,03756** | −0,04885 |
| building_train_2/singapore_1 | −0,02358 | **−0,02318** | −0,02358 | **−0,02318** |

En phoenix_4, `pid` obtiene −0,14632 y `fixed_setpoint` −0,08058.

v1 gana a `pid_water` en tres de los cuatro escenarios y pierde por muy poco en Singapur.

Los valores de v1 en Fairbanks y Denver difieren de la referencia en 0,0044 y 0,0006, dentro de la tolerancia,
mientras que `pid_water` coincide. Hipótesis: v1 enciende o apaga justo en el límite de la banda, y ahí un error
de redondeo cambia la decisión. M2 lo ha medido con `scripts/check_sensitivity.py`: un ruido de cinco millonésimas de
kelvin mueve v1 en 0,0013 en Fairbanks y 0,0027 en Denver. Es compatible con la hipótesis, pero no la demuestra.

### Comprobaciones de comportamiento

| Comprobación | Resultado |
|---|---|
| Dimensiones y tipos correctos en los 6 edificios | correcto (tests con simulador) |
| Sin errores en 4 climas y 4 tamaños | correcto |
| phoenix_4: pasos en horario de confort con alguna zona fuera de banda | 97 % (60 % de las zonas de media; a más de 1 °C, el 23 %). Con `pid_water`: casi 100 %, 76 % y 56 % |

## Limitaciones

- **Oscila: es su defecto principal.** Enfría de más, recalienta de más y vuelve a empezar, porque reacciona a la temperatura actual
  sin prever el efecto de su acción. En phoenix_4 hay zonas que saltan entre 16 y 31 °C. La oscilación va unida a peor
  puntuación (Spearman de 0,84 en los 30 escenarios), aunque eso no demuestra que sea la causa.
- **En Atlanta y Denver gasta más del doble que `pid_water`** con un confort parecido.

- No anticipa la inercia térmica más allá de la hora que da `comfort_mode_soon`.
- No aprovecha el aire exterior frío (sin economizador).
- **Gasta con el edificio vacío.** Mantiene la banda nocturna de cada zona también en fin de semana: el primer
  domingo en Fairbanks consume energía y `pid_water`, casi nada. Es una mejora clara para P4.
- **Enciende y apaga mucho.** En la muestra de Phoenix hay 106 cambios de marcha en un día, porque no tiene margen
  entre encender y apagar. `pid_water` hace aún más (156). Añadir histéresis es otra mejora posible.
- El recalentamiento es todo o nada, así que puede pasarse de temperatura.
- Los parámetros son los mismos en todos los climas.

## Para P4 y P5

La política que hay que mejorar ya no es v1, sino [v2](POLITICA_V2_RESUMEN.md) (0,0077). Cualquier política nueva se compara con 8640 pasos,
en los mismos escenarios y con `results/metrics/puntuaciones.csv`. `score_leaderboard.py` usa las referencias que publica el kit, que son de otra
versión del simulador.
