"""
Flask extension initialization and centralized ML runtime state management.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

from flask import current_app

from backend.ml.explainer import TreeSHAPExplainer
from backend.ml.predictor import BiomassPredictor
from backend.ml.registry import ModelRegistry


@dataclass
class BiomassMLState:
    """In-memory runtime state backed by ModelRegistry, BiomassPredictor, and TreeSHAPExplainer."""

    df: Any
    districts: List[str]
    years: List[int]
    district_means: Dict[str, Dict[str, float]]
    state_means: Dict[str, float]
    hybrid_model: Any
    rf_model: Any
    xgb_model: Any
    available_models: Dict[str, tuple]
    shap_explainer: Any
    shap_base_val: float
    comparison_records: List[Dict[str, Any]]
    global_shap_records: List[Dict[str, Any]]
    registry: ModelRegistry
    predictor: BiomassPredictor
    explainer_service: TreeSHAPExplainer
    artifact_metadata: Dict[str, Any] = field(default_factory=dict)


def build_ml_state(config) -> BiomassMLState:
    """
    Build a BiomassMLState instance from pre-trained artifacts via ModelRegistry.
    Never performs ad-hoc training at startup.
    """
    registry = ModelRegistry.from_config(config)
    return BiomassMLState(
        df=registry.df,
        districts=registry.districts,
        years=registry.years,
        district_means=registry.district_means,
        state_means=registry.state_means,
        hybrid_model=registry.hybrid_model,
        rf_model=registry.rf_model,
        xgb_model=registry.xgb_model,
        available_models=registry.available_models,
        shap_explainer=registry.explainer.raw_explainer,
        shap_base_val=registry.explainer.base_value,
        comparison_records=registry.comparison_records,
        global_shap_records=registry.global_shap_records,
        registry=registry,
        predictor=registry.predictor,
        explainer_service=registry.explainer,
        artifact_metadata=registry.get_metadata(),
    )


def get_ml_state(app=None) -> BiomassMLState:
    """Return lazily initialized BiomassMLState stored in app.extensions."""
    target_app = app or current_app
    state = target_app.extensions.get("biomass_state")
    if state is None:
        state = build_ml_state(target_app.config)
        target_app.extensions["biomass_state"] = state
    return state
