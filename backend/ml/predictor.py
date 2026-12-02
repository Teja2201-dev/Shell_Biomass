"""
Runtime prediction interface coordinating preprocessing, feature construction,
model inference, and industrial bioenergy utilization conversion.
"""

from __future__ import annotations

import math
from typing import Any, Dict, Mapping, Sequence, Tuple

import pandas as pd

from backend.ml.feature_engineering import apply_scenario_adjustments, build_feature_frame
from backend.ml.preprocessing import lookup_district_year_features
from backend.ml.schemas import DEFAULT_MODEL_KEY, FEATURES, PredictionError, PredictionOutput
from backend.services.biomass_utilization import calculate_utilization


class BiomassPredictor:
    """Stateless runtime inference facade backed by loaded dataset baselines and models."""

    def __init__(
        self,
        df: pd.DataFrame,
        district_means: Dict[str, Dict[str, float]],
        state_means: Dict[str, float],
        available_models: Dict[str, Tuple[str, Any]],
        features: Sequence[str] = FEATURES,
    ) -> None:
        self.df = df
        self.district_means = district_means
        self.state_means = state_means
        self.available_models = available_models
        self.features = list(features)

    def resolve_model(self, model_key: str, strict: bool = False) -> Tuple[str, str, Any]:
        """Resolve requested model key to (resolved_key, human_label, fitted_estimator)."""
        if model_key in self.available_models:
            label, estimator = self.available_models[model_key]
            return model_key, label, estimator
        if strict:
            raise PredictionError(
                f"Unknown model key '{model_key}'. Available models: {sorted(self.available_models)}"
            )
        fallback_key = DEFAULT_MODEL_KEY
        if fallback_key not in self.available_models:
            raise PredictionError("No default 'hybrid' estimator is loaded in ModelRegistry.")
        label, estimator = self.available_models[fallback_key]
        return fallback_key, label, estimator

    def predict_from_frame(
        self,
        input_df: pd.DataFrame,
        model_key: str = DEFAULT_MODEL_KEY,
        strict_model: bool = False,
    ) -> Tuple[str, str, float]:
        """Run single-row regression prediction and verify a finite scalar output."""
        resolved_key, model_label, active_model = self.resolve_model(
            model_key, strict=strict_model
        )
        try:
            raw_pred = float(active_model.predict(input_df)[0])
        except Exception as exc:
            raise PredictionError(
                f"Prediction failed for model '{resolved_key}': {exc}"
            ) from exc
        if not math.isfinite(raw_pred):
            raise PredictionError(
                f"Model '{resolved_key}' produced a non-finite prediction: {raw_pred!r}"
            )
        return resolved_key, model_label, raw_pred

    def predict_for_scenario(
        self,
        district: str,
        area_thousand_ha: float,
        soil_condition: str = "normal",
        weather_condition: str = "normal",
        model_key: str = DEFAULT_MODEL_KEY,
    ) -> PredictionOutput:
        """Predict shell biomass yield and utilization metrics for a district farm scenario."""
        base_feats = self.district_means.get(district, self.state_means)
        adjusted_feats = apply_scenario_adjustments(
            base_feats, soil_condition, weather_condition
        )
        input_df = build_feature_frame(adjusted_feats, features=self.features)
        resolved_key, model_label, pred_kg_ha = self.predict_from_frame(
            input_df, model_key=model_key
        )
        utilization = calculate_utilization(pred_kg_ha, area_thousand_ha)
        return PredictionOutput(
            model_key=resolved_key,
            model_label=model_label,
            predicted_biomass_kg_ha=pred_kg_ha,
            features_used=adjusted_feats,
            input_frame=input_df,
            utilization=utilization,
            is_archived=False,
            resolved_district=district,
        )

    def predict_for_district_year(
        self,
        district: str,
        year: int,
        model_key: str = DEFAULT_MODEL_KEY,
        area_thousand_ha: float = 100.0,
    ) -> Tuple[PredictionOutput, Any]:
        """
        Resolve historical or synthesized agro-climatic features for (district, year),
        compute prediction + utilization, and return optional archived dataset row.
        """
        feat_dict, archived_row, is_archived = lookup_district_year_features(
            df=self.df,
            district=district,
            year=year,
            district_means=self.district_means,
            state_means=self.state_means,
            features=self.features,
        )
        input_df = build_feature_frame(feat_dict, features=self.features)
        resolved_key, model_label, pred_kg_ha = self.predict_from_frame(
            input_df, model_key=model_key
        )
        if archived_row is not None and "Groundnut Area" in archived_row:
            area_thousand_ha = float(archived_row["Groundnut Area"])
        elif not self.df.empty and "Groundnut Area" in self.df.columns:
            dist_df = self.df[self.df["Dist Name"] == district]
            if not dist_df.empty:
                area_thousand_ha = float(dist_df["Groundnut Area"].mean())

        utilization = calculate_utilization(pred_kg_ha, area_thousand_ha)
        output = PredictionOutput(
            model_key=resolved_key,
            model_label=model_label,
            predicted_biomass_kg_ha=pred_kg_ha,
            features_used=feat_dict,
            input_frame=input_df,
            utilization=utilization,
            is_archived=is_archived,
            resolved_district=district,
        )
        return output, archived_row

    def predict_custom_features(
        self,
        feature_map: Mapping[str, float],
        area_thousand_ha: float = 1.0,
        model_key: str = DEFAULT_MODEL_KEY,
    ) -> PredictionOutput:
        """Predict shell biomass from an explicit feature dictionary."""
        input_df = build_feature_frame(feature_map, features=self.features)
        resolved_key, model_label, pred_kg_ha = self.predict_from_frame(
            input_df, model_key=model_key, strict_model=True
        )
        utilization = calculate_utilization(pred_kg_ha, area_thousand_ha)
        return PredictionOutput(
            model_key=resolved_key,
            model_label=model_label,
            predicted_biomass_kg_ha=pred_kg_ha,
            features_used=dict(feature_map),
            input_frame=input_df,
            utilization=utilization,
            is_archived=False,
            resolved_district="Custom",
        )
