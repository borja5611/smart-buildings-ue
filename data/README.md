# Datos

No hay datos externos: todo sale de simular los edificios del kit. La definición de cada columna y las reglas
de uso están en [`docs/CONTRATO_DATOS.md`](../docs/CONTRATO_DATOS.md).

| Carpeta | Contenido | En git |
|---|---|---|
| `sample/` | Tablas del mini-dataset (15 episodios de un día) y muestras del dataset completo: `p4_trainval`, `p5_test`, `p4_edificios_nuevos`, `p5_edificios_nuevos` y `firma_termica` | sí |
| `raw_mini/` | Episodios del mini-dataset, sin procesar | no |
| `raw/` | Los 240 episodios de 30 días, sin procesar (unos 5 GB) | no |
| `raw_ext/` | 108 episodios en edificios y climas nuevos (bloque M4) | no |
| `raw_v2/` | 166 episodios de la política v2 y sus variantes (bloques M5 y M6) | no |
| `raw_octubre/` | 65 episodios con el simulador de octubre, para comprobar la referencia publicada | no |
| `raw_v3/` | 97 episodios de la política v3 (bloque M9) | no |
| `ampliado/` | 1,5 millones de filas de entrenamiento con todas las columnas; viene con el repositorio | sí |
| `escenarios/`, `edificios/` | Planos y configuración de los edificios nuevos | no |
| `processed/` | Tablas del dataset completo; las de los edificios nuevos, en `processed/nuevos/` | no |

**Para entrenar, empieza por el [informe final](../docs/INFORME_FINAL.md) y la [guía de los datos](../docs/ENTREGA_COMPANEROS.md).** Para probar código basta con el mini-dataset de `sample/` (su único día es un domingo, sin horario de confort): los notebooks la usan si no encuentran `processed/`.

```python
import pandas as pd
df = pd.read_parquet("data/sample/zona_paso.parquet")
```

## Generar el dataset completo

En N terminales, con el N de `docs/PLAN_RECURSOS.md`:

```
python scripts/run_block.py M2 --worker k --of N
python scripts/block_status.py M2 --finalize
python scripts/build_tables.py --raw data/raw --out data/processed
```

La generación es determinista: con el mismo código y la misma máquina salen los mismos datos.

Cada episodio de `raw/<edificio>/<clima>/<política>/` tiene `obs.npy` (pasos + 1 filas), `act_cont.npy`,
`act_disc.npy`, `tracker.parquet` y `meta.json`.
