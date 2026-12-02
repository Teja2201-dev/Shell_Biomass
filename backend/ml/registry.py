"""
Thread-safe model and artifact registry preventing redundant disk reloads.
"""

from __future__ import annotations

import os
import threading
from typing import Any, Dict, List, Mapping, Optional, Tuple

from backend.ml.explainer import TreeSHAPExplainer
from backend.ml.loader import load_hybrid_artifact
from backend.ml.predictor import BiomassPredictor
from backend.ml.preprocessing import (
    compute_district_and_state_stats,
    load_csv_records,
    load_dataset,
)
from backend.ml.schemas import FEATURES, LoadedModelBundle, ModelArtifactError


class ModelRegistry:
    """
    Centralizes loading, caching, metadata exposure, predictor creation,
    and TreeSHAP explainer initialization for the Flask backend.
    """

    _lock = threading.RLock()
    _bundle_cache: Dict[Tuple[str, float, Tuple[str, ...]], LoadedModelBundle] = {}

    def __init__(
        self,
        bundle: LoadedModelBundle,
        df: Any,
        districts: List[str],
        years: List[int],
        district_means: Dict[str, Dict[str, float]],
        state_means: Dict[str, float],
        comparison_records: List[Dict[str, Any]],
        global_shap_records: List[Dict[str, Any]],
        features: Tuple[str, ...] = tuple(FEATURES),
    ) -> None:
        self.bundle = bundle
        self.df = df
        self.districts = districts
        self.years = years
        self.district_means = district_means
        self.state_means = state_means
        self.comparison_records = comparison_records
        self.global_shap_records = global_shap_records
        self.features = features

        self.explainer = TreeSHAPExplainer(bundle.rf_model, features=features)
        self.predictor = BiomassPredictor(
            df=df,
            district_means=district_means,
            state_means=state_means,
            available_models=bundle.available_models,
            features=features,
        )

    @classmethod
    def clear_cache(cls) -> None:
        """Clear cached model bundles (primarily for isolated tests)."""
        with cls._lock:
            cls._bundle_cache.clear()

    @classmethod
    def get_or_load_bundle(
        cls,
        model_path: str,
        features: Tuple[str, ...] = tuple(FEATURES),
        use_cache: bool = True,
    ) -> LoadedModelBundle:
        """Return a cached LoadedModelBundle keyed by absolute path and mtime."""
        if not model_path or not os.path.exists(model_path):
            return load_hybrid_artifact(model_path, expected_features=features)

        abs_path = os.path.abspath(model_path)
        mtime = float(os.path.getmtime(abs_path))
        cache_key = (abs_path, mtime, features)

        with cls._lock:
            if use_cache and cache_key in cls._bundle_cache:
                return cls._bundle_cache[cache_key]
            bundle = load_hybrid_artifact(abs_path, expected_features=features)
            if use_cache:
                cls._bundle_cache[cache_key] = bundle
            return bundle

    @classmethod
    def from_config(cls, config: Mapping[str, Any], use_cache: bool = True) -> "ModelRegistry":
        """Build a fully initialized ModelRegistry from Flask application config."""
        features = tuple(config.get("FEATURES", FEATURES))
        data_path = config["DATA_PATH"]
        model_path = config["MODEL_PATH"]
        comparison_csv = config.get("COMPARISON_CSV", "")
        shap_csv = config.get("SHAP_CSV", "")

        df = load_dataset(data_path)
        districts, years, district_means, state_means = compute_district_and_state_stats(
            df, features=features
        )
        bundle = cls.get_or_load_bundle(
            model_path=model_path,
            features=features,
            use_cache=use_cache,
        )
        comparison_records = load_csv_records(comparison_csv)
        global_shap_records = load_csv_records(shap_csv)

        return cls(
            bundle=bundle,
            df=df,
            districts=districts,
            years=years,
            district_means=district_means,
            state_means=state_means,
            comparison_records=comparison_records,
            global_shap_records=global_shap_records,
            features=features,
        )

    @property
    def hybrid_model(self) -> Any:
        return self.bundle.hybrid_model

    @property
    def rf_model(self) -> Any:
        return self.bundle.rf_model

    @property
    def xgb_model(self) -> Any:
        return self.bundle.xgb_model

    @property
    def available_models(self) -> Dict[str, Tuple[str, Any]]:
        return self.bundle.available_models

    def get_model(self, model_key: str) -> Any:
        """Retrieve estimator by key or raise ModelArtifactError."""
        if model_key not in self.bundle.available_models:
            raise ModelArtifactError(
                f"Requested model '{model_key}' is not registered."
            )
        return self.bundle.available_models[model_key][1]

    def get_metadata(self) -> Dict[str, Any]:
        """Return serializable metadata about loaded models and artifact provenance."""
        meta = self.bundle.metadata
        return {
            "model_path": meta.model_path,
            "model_type": meta.model_type,
            "size_bytes": meta.size_bytes,
            "modified_timestamp": meta.modified_timestamp,
            "sha256": meta.sha256,
            "version_tag": meta.version_tag,
            "feature_names": list(meta.feature_names),
            "estimators": list(meta.estimators),
            "available_model_keys": list(self.bundle.available_models.keys()),
        }
