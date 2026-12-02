"""
Runtime Machine Learning package for the Groundnut Shell Biomass Estimation System.

Provides modular schemas, preprocessing, feature engineering, artifact loading,
model registry, inference, TreeSHAP explainability, and evaluation utilities
without performing any model training at import or startup time.
"""

from backend.ml.evaluation import compute_regression_metrics, evaluate_estimator
from backend.ml.explainer import TreeSHAPExplainer, generate_shap_narrative
from backend.ml.feature_engineering import (
    apply_scenario_adjustments,
    build_feature_frame,
    validate_feature_mapping,
)
from backend.ml.loader import ArtifactInspector, load_hybrid_artifact
from backend.ml.predictor import BiomassPredictor
from backend.ml.preprocessing import (
    compute_district_and_state_stats,
    load_csv_records,
    load_dataset,
    lookup_district_year_features,
    synthesize_unarchived_features,
)
from backend.ml.registry import ModelRegistry
from backend.ml.schemas import (
    DEFAULT_MODEL_KEY,
    FEATURES,
    FEATURE_NAMES,
    MODEL_LABELS,
    TARGET,
    ArtifactMetadata,
    DatasetValidationError,
    ExplanationError,
    LoadedModelBundle,
    ModelArtifactError,
    PredictionError,
    PredictionOutput,
)

__all__ = [
    "ArtifactInspector",
    "ArtifactMetadata",
    "BiomassPredictor",
    "DEFAULT_MODEL_KEY",
    "DatasetValidationError",
    "ExplanationError",
    "FEATURES",
    "FEATURE_NAMES",
    "LoadedModelBundle",
    "MODEL_LABELS",
    "ModelArtifactError",
    "ModelRegistry",
    "PredictionError",
    "PredictionOutput",
    "TARGET",
    "TreeSHAPExplainer",
    "apply_scenario_adjustments",
    "build_feature_frame",
    "compute_district_and_state_stats",
    "compute_regression_metrics",
    "evaluate_estimator",
    "generate_shap_narrative",
    "load_csv_records",
    "load_dataset",
    "load_hybrid_artifact",
    "lookup_district_year_features",
    "synthesize_unarchived_features",
    "validate_feature_mapping",
]
