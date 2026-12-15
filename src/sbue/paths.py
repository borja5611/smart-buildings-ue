"""Rutas del proyecto, calculadas desde la ubicación de este fichero."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
KIT_SCENARIOS = REPO_ROOT / "smart_buildings" / "training_scenarios"
DATA_RAW = REPO_ROOT / "data" / "raw"
DATA_RAW_MINI = REPO_ROOT / "data" / "raw_mini"
DATA_PROCESSED = REPO_ROOT / "data" / "processed"
DATA_SAMPLE = REPO_ROOT / "data" / "sample"
RESULTS = REPO_ROOT / "results"
FIGURES = RESULTS / "figures"
METRICS = RESULTS / "metrics"
LOGS = RESULTS / "logs"
