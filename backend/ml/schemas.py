"""
Typed contracts, feature schemas, model metadata, and ML exceptions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Tuple

from backend.config import FEATURES, FEATURE_NAMES, TARGET

DEFAULT_MODEL_KEY = "hybrid"

MODEL_LABELS: Dict[str, str] = {
    "hybrid": "Improved Hybrid Model (Ensemble)",
    "rf": "Random Forest Regressor (Baseline)",
    "xgb": "XGBoost Regressor (Baseline)",
}


class ModelArtifactError(RuntimeError):
    """Raised when a serialized model artifact is missing, unreadable, or invalid."""


class DatasetValidationError(ValueError):
    """Raised when an input dataset fails schema or integrity validation."""


class PredictionError(RuntimeError):
    """Raised when runtime prediction fails due to invalid inputs or model state."""


class ExplanationError(RuntimeError):
    """Raised when TreeSHAP explanation generation fails."""


@dataclass(frozen=True)
class ArtifactMetadata:
    """Metadata describing a loaded serialized model artifact on disk."""

    model_path: str
    model_type: str
    size_bytes: int
    modified_timestamp: float
    sha256: str
    feature_names: Tuple[str, ...]
    estimators: Tuple[str, ...]
    version_tag: str


@dataclass
class LoadedModelBundle:
    """Container holding loaded runtime estimators and artifact metadata."""

    hybrid_model: Any
    rf_model: Any
    xgb_model: Any
    metadata: ArtifactMetadata
    available_models: Dict[str, Tuple[str, Any]] = field(default_factory=dict)


@dataclass
class PredictionOutput:
    """Structured output returned by BiomassPredictor."""

    model_key: str
    model_label: str
    predicted_biomass_kg_ha: float
    features_used: Dict[str, float]
    input_frame: Any
    utilization: Dict[str, float]
    is_archived: bool = False
    resolved_district: str = ""
