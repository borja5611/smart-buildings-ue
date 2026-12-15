# Contrato de interfaz de la política

Acordado entre P1 (integración) y P2 (simulador). Si P4 cambia la política, esto es lo que no puede romper.

## Dónde vive

`smart_buildings/baselines/transfer_policy.py`, clase `TransferPolicy`, registrada con la clave `transfer` en
`POLICY_MAP` (`smart_buildings/evaluate.py`). La plantilla original del kit se conserva en
`transfer_policy_original.py`.

## Interfaz

```python
class TransferPolicy:
    name = "transfer"

    def __init__(self, building_meta_data, action_spec): ...   # una vez por edificio

    def get_action(self, obs):                                  # 8640 veces por episodio
        return {"continuous_action": ...,   # float32, forma (3K + 2 + 2V,), valores en [-1, 1]
                "discrete_action": ...}     # int32, forma (K + 1,), valores 0 o 1
```

`obs` es un vector float32 cuya longitud depende del edificio. `validate_action` rechaza formas incorrectas.

## Qué contiene `building_meta_data`

| Clave | Contenido |
|---|---|
| `observation_field_names` | Nombre de cada posición de la observación |
| `zone_temp_indices` | Posiciones de las temperaturas de zona |
| `observation_normalization_metadata` | Media, varianza y desviación de los campos normalizados |
| `action_normalization_metadata` | Rango nativo y normalizado de cada consigna |
| `temp_indices`, `recirculation_indices` | Acción de temperatura y recirculación de cada AHU (K elementos) |
| `pressure_indices` | Presión de cada AHU y, en último lugar, la del agua caliente (K+1 elementos) |
| `water_indices` | Temperatura del agua caliente (1 elemento) |
| `zone_action_indices` | `"VAV_n"` → posiciones de su compuerta y de su recalentamiento |
| `ahu_zone_assignments` | `"ahu_k"` → salas que sirve; `room_n` corresponde a `VAV_n` |
| `n_continuous_action`, `n_discrete_action` | Tamaños de la acción |
| `comfort_temp_window`, `eco_temp_window` | Bandas de temperatura en K, en horario de confort y fuera de él |
| `morning_start_hour`, `evening_start_hour`, `holidays`, `time_zone` | Calendario de confort |
| `floor_plan`, `zone_map`, `num_floors` | Planos y número de plantas |

## Restricciones

- **Sin Internet** ni ficheros externos en tiempo de ejecución.
- **Sin estado compartido entre edificios:** cada edificio crea su propia instancia.
- **Determinista:** la misma observación y el mismo historial dan la misma acción.
- **Menos de 5 ms por llamada** a `get_action`. Lo comprueba `tests/test_policy_v1.py`.
- **Sin posiciones escritas a mano** ni referencias al nombre de un edificio o de un clima.
- **Autocontenida:** no importa `sbue`, para que funcione solo con el kit.

## Cómo se ejecuta

| Para qué | Comando (desde la raíz, con el venv activo) |
|---|---|
| Un escenario completo | `python -m smart_buildings.evaluate --policies transfer --buildings building_train_8 --weathers atlanta_1` |
| Prueba rápida de un día | el anterior con `--steps 288` |
| Los 30 escenarios, en N terminales | `python scripts/run_block.py M3 --worker k --of N` |
| Puntuar | `python score_leaderboard.py smart_buildings/results/full_v1 --policy transfer --expect 30` |
| Notebook de entrega | `entrega/notebook_entrega.ipynb`, kernel «Python (sbue)» |

Los resultados de menos de 8640 pasos no son comparables con los de episodios completos.
