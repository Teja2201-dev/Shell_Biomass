"""Shared configuration and path defaults for offline ML pipeline stages."""

from __future__ import annotations

import os
from pathlib import Path

from backend.config import FEATURES, FEATURE_NAMES, PROJECT_ROOT, TARGET

ROOT_DIR = Path(PROJECT_ROOT)
RAW_DATA_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DATA_DIR = ROOT_DIR / "data" / "processed"
MODELS_DIR = ROOT_DIR / "04_MODELS"
OUTPUTS_DIR = ROOT_DIR / "outputs"

DEFAULT_ICRISAT_PATH = RAW_DATA_DIR / "icrisat_andhra_pradesh_groundnut_2000_2017.csv"
DEFAULT_NASA_PATH = PROCESSED_DATA_DIR / "nasa_all_districts_2000_2017.csv"
DEFAULT_MODIS_PATH = PROCESSED_DATA_DIR / "modis_all_districts_2000_2017.csv"
DEFAULT_MERGED_PATH = PROCESSED_DATA_DIR / "final_multisource_dataset_2000_2017.csv"
DEFAULT_DATASET_PATH = PROCESSED_DATA_DIR / "groundnut_biomass_dataset_2000_2017.csv"
DEFAULT_HYBRID_MODEL_PATH = MODELS_DIR / "hybrid_biomass_model.pkl"


def ensure_dir(path: os.PathLike[str] | str) -> Path:
    resolved = Path(path)
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved


__all__ = [
    "DEFAULT_DATASET_PATH",
    "DEFAULT_HYBRID_MODEL_PATH",
    "DEFAULT_ICRISAT_PATH",
    "DEFAULT_MERGED_PATH",
    "DEFAULT_MODIS_PATH",
    "DEFAULT_NASA_PATH",
    "FEATURES",
    "FEATURE_NAMES",
    "MODELS_DIR",
    "OUTPUTS_DIR",
    "PROCESSED_DATA_DIR",
    "RAW_DATA_DIR",
    "ROOT_DIR",
    "TARGET",
    "ensure_dir",
]
