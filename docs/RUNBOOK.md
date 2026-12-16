# Cómo repetir las simulaciones

**No hace falta para P4 ni P5:** todo está ya simulado. Esto sirve para repetirlo o para lanzar un experimento nuevo.

Las simulaciones se agrupan en bloques. Cada bloque se reparte entre varias terminales, y todas deben usar el mismo número total (`--of`).

## Lanzar un bloque

Desde la raíz del repositorio. Cambia `M5` por el bloque y `8` por el número de terminales.

**Windows (PowerShell)**

```powershell
# 1. Abre 8 ventanas
1..8 | ForEach-Object { Start-Process powershell -ArgumentList '-NoExit','-Command',"cd '$PWD'; .venv\Scripts\python scripts\run_block.py M5 --worker $_ --of 8" }
# 2. Progreso
.venv\Scripts\python scripts\block_status.py M5 --watch
# 3. Al terminar, una sola vez
.venv\Scripts\python scripts\block_status.py M5 --finalize
```

**macOS y Linux (bash)**

```bash
for k in $(seq 8); do .venv/bin/python scripts/run_block.py M5 --worker $k --of 8 > M5_$k.log 2>&1 & done
.venv/bin/python scripts/block_status.py M5 --watch
.venv/bin/python scripts/block_status.py M5 --finalize
```

- **Cuántas terminales:** una por núcleo físico, con 1,3 GB de RAM libre para cada una. `scripts/plan_recursos.py` lo calcula para tu equipo.
- **Si se corta:** repite el mismo comando. Lo hecho se salta.
- **Si falla un trabajo:** el resto sigue. Su registro está en `results/logs/<BLOQUE>/jobs/`. Para repetirlo: `run_block.py <BLOQUE> --force-job <TRABAJO>`.
- **Ver qué hará sin ejecutar nada:** añade `--dry-run`.
- El resumen queda en `results/logs/<BLOQUE>/RESUMEN_<BLOQUE>.md`.

## Qué hace cada bloque

| Bloque | Qué hace | Trabajos | Duración en nuestro PC (terminales) |
|---|---|---|---|
| M1 | Pruebas cortas y mini-dataset | 30 | 6 min (5) |
| M2 | Dataset: 30 escenarios × 8 políticas × 30 días | 247 | 5 h 28 min (8) |
| M3 | v1 con el programa oficial | 30 | 49 min (12) |
| M4 | Edificios y climas nuevos, y v1 con el simulador de octubre | 173 | 4 h 40 min de cálculo (12) |
| M5 | v2 en los 30 escenarios del kit y los 36 nuevos | 66 | 1 h 57 min (12) |
| M6 | Cuatro variantes de v2, para saber qué aporta cada pieza | 100 | 2 h 30 min (12) |
| M7 | Variantes nuevas de v2. Opcional, sin lanzar | 25 | — |
| M8 | v2 con el evaluador oficial y con el simulador de octubre | 61 | 1 h 30 min (8) |
| S0 | v3: ¿se puede guardar y restaurar el simulador con exactitud? | 1 | 2 min (1) |
| G1 | v3: cuánto se podría ganar, en el gemelo | 100 | unos 12 min (8) |
| S1 | v3: Montecarlo de 150 mañanas | 25 | 53 min (8) |
| M9 | v3 en 49 escenarios y sus dos piezas por separado | 97 | 3 h 49 min (8) |
| M10 | v3 en el test. **No se lanzó**, porque v3 no se adoptó | 17 | — |

Orden: M1, M2, entrenar el modelo de v2 (`train_thermal.py`), M3, M4, M5 y M6. Antes de M4, M5, M6, M8 y M9 hay que generar los escenarios nuevos con
`prepare_extension.py`. Para v3: S0, G1, S1, `fit_start_model.py` y M9.

**M2 termina como FALLIDO y es lo esperado:** el kit publica sus referencias con una versión anterior del simulador
(decisión D28 de [DECISIONES](DECISIONES.md)).

## Después de simular: tablas y notebooks

No simulan. En este orden, con el entorno activado:

```
python scripts/build_tables.py --raw data/raw --out data/processed
python scripts/build_tables.py --raw data/raw_ext --out data/processed/nuevos
python scripts/make_handoff.py
python scripts/make_scores.py
python scripts/make_comparison.py
python scripts/make_oscillation.py
python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.kernel_name=sbue notebooks/07_politica_v2.ipynb
```
