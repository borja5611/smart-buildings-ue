"""Rutas del proyecto, calculadas desde la ubicación de este fichero."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
KIT_SCENARIOS = REPO_ROOT / "smart_buildings" / "training_scenarios"
DATA_RAW = REPO_ROOT / "data" / "raw"
DATA_RAW_EXT = REPO_ROOT / "data" / "raw_ext"  # edificios y climas nuevos (M4)
DATA_RAW_OCT = REPO_ROOT / "data" / "raw_octubre"  # simulador de octubre (M4)
EXTRA_BUILDINGS = REPO_ROOT / "data" / "edificios"
EXTRA_SCENARIOS = REPO_ROOT / "data" / "escenarios"
KIT_OCTUBRE = REPO_ROOT / "data" / "kit_octubre"
DATA_RAW_V2 = REPO_ROOT / "data" / "raw_v2"  # política v2 y variantes (M5 y M6)
DATA_RAW_V3 = REPO_ROOT / "data" / "raw_v3"  # política v3 (M9 y M10)
DATA_RAW_MINI = REPO_ROOT / "data" / "raw_mini"
DATA_PROCESSED = REPO_ROOT / "data" / "processed"
DATA_SAMPLE = REPO_ROOT / "data" / "sample"
RESULTS = REPO_ROOT / "results"
FIGURES = RESULTS / "figures"
METRICS = RESULTS / "metrics"
LOGS = RESULTS / "logs"
RESULTS_V3 = RESULTS / "v3"
MODELS_V3 = REPO_ROOT / "models" / "v3"
