"""
Safe serialized model artifact inspection and loading.

Never triggers model training or silent fallback fitting during runtime startup.
"""

from __future__ import annotations

import hashlib
import json
import os
import pickle
from typing import Any, Dict, Sequence, Tuple

from backend.ml.schemas import (
    FEATURES,
    MODEL_LABELS,
    ArtifactMetadata,
    LoadedModelBundle,
    ModelArtifactError,
)


class ArtifactInspector:
    """Compute integrity hashes and inspect fitted estimator metadata."""

    @staticmethod
    def sha256_file(path: str) -> str:
        digest = hashlib.sha256()
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(65536), b""):
                digest.update(chunk)
        return digest.hexdigest()

    @classmethod
    def extract_metadata(cls, model_path: str, model: Any) -> ArtifactMetadata:
        stat = os.stat(model_path)
        sha256 = cls.sha256_file(model_path)

        raw_features = getattr(model, "feature_names_in_", FEATURES)
        feature_names = tuple(str(f) for f in raw_features)

        named = getattr(model, "named_estimators_", {})
        estimators = tuple(str(k) for k in named.keys()) if isinstance(named, dict) else ()

        version_tag = sha256[:12]
        sidecar_path = f"{model_path}.meta.json"
        if os.path.exists(sidecar_path):
            try:
                with open(sidecar_path, "r", encoding="utf-8") as meta_file:
                    sidecar = json.load(meta_file)
                if isinstance(sidecar, dict) and sidecar.get("version"):
                    version_tag = str(sidecar["version"])
            except (OSError, ValueError):
                pass

        return ArtifactMetadata(
            model_path=os.path.abspath(model_path),
            model_type=type(model).__name__,
            size_bytes=int(stat.st_size),
            modified_timestamp=float(stat.st_mtime),
            sha256=sha256,
            feature_names=feature_names,
            estimators=estimators,
            version_tag=version_tag,
        )


def _load_pickle(path: str) -> Any:
    if not path or not os.path.exists(path):
        raise ModelArtifactError(
            f"Pre-trained model artifact not found at '{path}'. "
            "Run the offline training pipeline before starting the web server."
        )
    if os.path.getsize(path) == 0:
        raise ModelArtifactError(
            f"Model artifact at '{path}' is empty (0 bytes) and cannot be loaded."
        )
    try:
        with open(path, "rb") as handle:
            return pickle.load(handle)
    except (OSError, pickle.UnpicklingError, EOFError, AttributeError, ImportError, ValueError) as exc:
        raise ModelArtifactError(
            f"Failed to deserialize model artifact at '{path}': {exc}"
        ) from exc


def _resolve_companion_estimator(
    named: Dict[str, Any],
    primary_key: str,
    alias_key: str,
    fallback_path: str | None,
) -> Any:
    estimator = named.get(primary_key) or named.get(alias_key)
    if estimator is not None:
        return estimator
    if fallback_path and os.path.exists(fallback_path):
        return _load_pickle(fallback_path)
    return None


def load_hybrid_artifact(
    model_path: str,
    expected_features: Sequence[str] = FEATURES,
    rf_fallback_path: str | None = None,
    xgb_fallback_path: str | None = None,
) -> LoadedModelBundle:
    """
    Load the serialized hybrid ensemble artifact and extract its fitted RF and XGB
    estimators, validating feature alignment without performing any runtime fitting.
    """
    hybrid_model = _load_pickle(model_path)

    if not hasattr(hybrid_model, "predict"):
        raise ModelArtifactError(
            f"Loaded object from '{model_path}' is not a valid predictor (missing 'predict')."
        )

    expected_tuple = tuple(expected_features)
    actual_features = getattr(hybrid_model, "feature_names_in_", None)
    if actual_features is not None and tuple(str(f) for f in actual_features) != expected_tuple:
        raise ModelArtifactError(
            f"Model artifact '{model_path}' feature mismatch: "
            f"expected {expected_tuple}, got {tuple(actual_features)}."
        )

    named = getattr(hybrid_model, "named_estimators_", None)
    if not isinstance(named, dict):
        named = {}

    rf_model = _resolve_companion_estimator(named, "random_forest", "rf", rf_fallback_path)
    xgb_model = _resolve_companion_estimator(named, "xgboost", "xgb", xgb_fallback_path)

    if rf_model is None or not hasattr(rf_model, "predict"):
        raise ModelArtifactError(
            f"Model artifact '{model_path}' does not contain a fitted 'random_forest' estimator."
        )
    if xgb_model is None or not hasattr(xgb_model, "predict"):
        raise ModelArtifactError(
            f"Model artifact '{model_path}' does not contain a fitted 'xgboost' estimator."
        )

    metadata = ArtifactInspector.extract_metadata(model_path, hybrid_model)
    available_models: Dict[str, Tuple[str, Any]] = {
        "hybrid": (MODEL_LABELS["hybrid"], hybrid_model),
        "rf": (MODEL_LABELS["rf"], rf_model),
        "xgb": (MODEL_LABELS["xgb"], xgb_model),
    }

    return LoadedModelBundle(
        hybrid_model=hybrid_model,
        rf_model=rf_model,
        xgb_model=xgb_model,
        metadata=metadata,
        available_models=available_models,
    )
