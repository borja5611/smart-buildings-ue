# Instalación

## Requisitos

- **Python 3.12** exactamente. Con 3.13 no funciona, porque numba 0.60.0 no lo admite.
- git, solo para clonar. Con el ZIP de la entrega no hace falta: se descomprime y se empieza en `cd smart-buildings-ue`.
- 4 GB de RAM libres para una simulación. Para lanzar varias a la vez, ver `docs/PLAN_RECURSOS.md`.

No hace falta GPU ni conexión a Internet una vez instaladas las dependencias. La única excepción es
`scripts/check_kit_version.py`, que descarga la versión de octubre del kit si no encuentra la historia de git.

## Pasos en Windows (PowerShell)

```powershell
git clone https://github.com/borja5611/smart-buildings-ue.git
cd smart-buildings-ue
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m ipykernel install --user --name sbue --display-name "Python (sbue)"
```

- Si `Activate.ps1` está bloqueado: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. También puedes
  no activar el entorno y llamar siempre a `.\.venv\Scripts\python.exe`, que es lo que hace el runbook.
- Si `py -3.12` no encuentra la versión, instala Python 3.12 desde python.org. Si tienes conda o
  miniforge con Python 3.12, sirve igual: `<ruta de miniforge3>\python.exe -m venv .venv`. Así se creó el
  entorno de la torre de Borja.

## Pasos en macOS y Linux (bash)

```bash
git clone https://github.com/borja5611/smart-buildings-ue.git
cd smart-buildings-ue
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m ipykernel install --user --name sbue --display-name "Python (sbue)"
```

## Verificación

```
python -c "import numpy, numba, pyarrow; print(numpy.__version__, numba.__version__, pyarrow.__version__)"
python -m pytest -m "not sim"
```

La primera línea debe mostrar `2.0.2 0.60.0 18.1.0`. La segunda ejecuta en segundos las pruebas que no
necesitan el simulador. Para comprobar también el simulador (unos minutos): `python -m pytest -m sim`.

Las versiones exactas con las que se obtuvieron los resultados están en `results/env/`.

## Errores típicos

| Síntoma | Causa | Solución |
|---|---|---|
| numba falla al importar | numpy ≥ 2.1 | `pip install numpy==2.0.2` |
| No se puede instalar numba 0.60.0 | El venv no es de Python 3.12 | Borra `.venv` y créalo con 3.12 |
| `pip install -e .` falla por `README.md` | `pyproject.toml` exige un README en la raíz | No lo borres ni lo muevas |
| `No config.gin at …` o no encuentra el clima | Las rutas son relativas a la raíz del repo | Ejecuta los comandos desde la raíz |
| `UnicodeEncodeError` en Windows con un script del kit | La consola usa cp1252 | `$env:PYTHONUTF8 = "1"` |
| El notebook no encuentra el kernel `sbue` | Falta registrarlo | Repite el paso de `ipykernel install` |

## Si algo falla

1. Guarda el **error completo**, no solo la última línea.
2. Anota el **sistema operativo**, la versión de Python y el **comando exacto**.
3. Pásaselo a Borja (P2) con esos tres datos.

**Nunca modifiques el simulador para esconder un error.** Los resultados dejarían de ser comparables con
los del resto del equipo. Los únicos ficheros del kit que tocamos están en `docs/DECISIONES.md`.

## El README del kit en diez líneas

El original está en `docs/README_kit.md`.

1. Se busca **una sola política** que controle la climatización de 30 escenarios: 6 edificios × 5 climas.
2. Instalación: `pip install -e .`
3. Ver un escenario: `python -m smart_buildings.run_environment --building building_train_1 --weather fairbanks_1`.
4. Evaluar una política: `python -m smart_buildings.evaluate --policies transfer`.
5. La política se escribe en `smart_buildings/baselines/transfer_policy.py`.
6. Necesita dos métodos: `__init__(building_meta_data, action_spec)` y `get_action(obs)`.
7. El tamaño de la observación y de la acción cambia con el edificio: los índices se leen de los metadatos.
8. La recompensa pesa confort 0,6, energía 0,2 y carbono 0,2, y nunca es positiva.
9. Un episodio son 8640 pasos de 5 minutos (30 días). Los más cortos no son comparables.
10. `score_leaderboard.py` calcula la puntuación y la compara con las cuatro baselines. Menor es mejor.
