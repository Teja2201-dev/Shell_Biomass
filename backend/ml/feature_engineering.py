"""
Feature engineering and ordered feature matrix construction for runtime inference.
"""

from __future__ import annotations

import math
from typing import Dict, Mapping, Sequence

import pandas as pd

from backend.ml.schemas import DatasetValidationError, FEATURES


def apply_scenario_adjustments(
    base_feats: Mapping[str, float],
    soil_type: str,
    weather_type: str,
) -> Dict[str, float]:
    """Apply soil moisture and weather stress adjustments to baseline climatology."""
    adjusted = dict(base_feats)

    if soil_type == "dry":
        adjusted["mean_root_zone_soil_wetness"] = max(
            0.2, adjusted["mean_root_zone_soil_wetness"] * 0.75
        )
        adjusted["mean_ndvi"] = max(0.1, adjusted["mean_ndvi"] * 0.85)
    elif soil_type == "irrigated":
        adjusted["mean_root_zone_soil_wetness"] = min(
            0.9, adjusted["mean_root_zone_soil_wetness"] * 1.25
        )
        adjusted["mean_ndvi"] = min(0.65, adjusted["mean_ndvi"] * 1.20)

    if weather_type == "drought":
        adjusted["annual_precipitation_mm"] = adjusted["annual_precipitation_mm"] * 0.65
        adjusted["mean_temperature_C"] = adjusted["mean_temperature_C"] + 1.2
        adjusted["mean_relative_humidity_pct"] = (
            adjusted["mean_relative_humidity_pct"] * 0.85
        )
    elif weather_type == "abundant":
        adjusted["annual_precipitation_mm"] = adjusted["annual_precipitation_mm"] * 1.35
        adjusted["mean_relative_humidity_pct"] = min(
            90.0, adjusted["mean_relative_humidity_pct"] * 1.15
        )

    return adjusted


def validate_feature_mapping(
    feature_map: Mapping[str, float],
    features: Sequence[str] = FEATURES,
) -> Dict[str, float]:
    """Ensure every expected feature key exists and holds a finite numeric value."""
    clean: Dict[str, float] = {}
    for feat in features:
        if feat not in feature_map:
            raise DatasetValidationError(f"Missing required model feature '{feat}'.")
        try:
            val = float(feature_map[feat])
        except (TypeError, ValueError) as exc:
            raise DatasetValidationError(
                f"Feature '{feat}' has non-numeric value: {feature_map[feat]!r}"
            ) from exc
        if not math.isfinite(val):
            raise DatasetValidationError(
                f"Feature '{feat}' has non-finite value: {val!r}"
            )
        clean[feat] = val
    return clean


def build_feature_frame(
    feature_map: Mapping[str, float],
    features: Sequence[str] = FEATURES,
) -> pd.DataFrame:
    """Build a single-row DataFrame preserving exact training column order."""
    ordered = validate_feature_mapping(feature_map, features=features)
    feature_cols = list(features)
    return pd.DataFrame([[ordered[col] for col in feature_cols]], columns=feature_cols)
