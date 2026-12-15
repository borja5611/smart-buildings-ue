# Datos

No hay datos externos: todo sale de simular los edificios del kit. La definición de cada columna y las reglas
de uso están en [`docs/CONTRATO_DATOS.md`](../docs/CONTRATO_DATOS.md).

| Carpeta | Contenido | En git |
|---|---|---|
| `sample/` | Tablas del mini-dataset (15 episodios de un día) y muestras del dataset completo: `p4_trainval`, `p5_test` y `firma_termica` | sí |
| `raw_mini/` | Episodios del mini-dataset, sin procesar | no |
| `raw/` | Los 240 episodios de 30 días, sin procesar (unos 5 GB) | no |
| `processed/` | Tablas del dataset completo | no |

**Para entrenar, empieza por [ENTREGA_COMPANEROS](../docs/ENTREGA_COMPANEROS.md).** Para probar código basta con el mini-dataset de `sample/` (su único día es un domingo, sin horario de confort): los notebooks la usan si no encuentran `processed/`.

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
