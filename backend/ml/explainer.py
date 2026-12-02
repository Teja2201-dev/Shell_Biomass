"""
TreeSHAP explainability service and plain-English agronomic narrative builder.
"""

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Sequence

import numpy as np
import pandas as pd
import shap

from backend.ml.schemas import ExplanationError, FEATURES, FEATURE_NAMES


class TreeSHAPExplainer:
    """Reusable TreeSHAP explainer initialized once per fitted tree model."""

    def __init__(
        self,
        tree_model: Any,
        features: Sequence[str] = FEATURES,
        feature_names: Mapping[str, str] = FEATURE_NAMES,
    ) -> None:
        if tree_model is None or not hasattr(tree_model, "predict"):
            raise ExplanationError("TreeSHAPExplainer requires a valid fitted tree model.")

        self.model = tree_model
        self.features = list(features)
        self.feature_names = dict(feature_names)
        try:
            self._explainer = shap.TreeExplainer(tree_model)
            expected = self._explainer.expected_value
            self.base_value = (
                float(expected[0])
                if isinstance(expected, (np.ndarray, list))
                else float(expected)
            )
        except Exception as exc:
            raise ExplanationError(f"Failed to initialize TreeSHAP explainer: {exc}") from exc

    @property
    def raw_explainer(self) -> Any:
        """Expose underlying shap.TreeExplainer for compatibility with helper callers."""
        return self._explainer

    def compute_attributions(
        self,
        input_df: pd.DataFrame,
        feature_vals: Mapping[str, float],
    ) -> List[Dict[str, Any]]:
        """Compute sorted SHAP attribution records for a single prediction row."""
        if input_df is None or input_df.empty:
            raise ExplanationError("Cannot compute SHAP attributions for empty feature input.")
        try:
            shap_values = self._explainer.shap_values(input_df)[0]
        except Exception as exc:
            raise ExplanationError(f"TreeSHAP attribution calculation failed: {exc}") from exc

        max_imp = max([abs(float(v)) for v in shap_values]) if len(shap_values) > 0 else 1.0
        if max_imp == 0:
            max_imp = 1.0

        records: List[Dict[str, Any]] = []
        for feat, impact in zip(self.features, shap_values):
            impact_val = float(impact)
            records.append(
                {
                    "feature": self.feature_names[feat],
                    "key": feat,
                    "val": round(float(feature_vals[feat]), 2),
                    "impact": impact_val,
                    "rel_pct": round(abs(impact_val) / max_imp * 100.0, 1),
                }
            )
        records.sort(key=lambda item: abs(item["impact"]), reverse=True)
        return records

    def explain_prediction(
        self,
        pred: float,
        input_df: pd.DataFrame,
        feature_vals: Mapping[str, float],
        place_name: str,
        context_label: str,
    ) -> tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """Compute attributions and generate the corresponding narrative payload."""
        shap_records = self.compute_attributions(input_df, feature_vals)
        narrative = generate_shap_narrative(
            pred=pred,
            base_val=self.base_value,
            shap_records=shap_records,
            place_name=place_name,
            context_label=context_label,
        )
        return shap_records, narrative


def generate_shap_narrative(
    pred: float,
    base_val: float,
    shap_records: List[Dict[str, Any]],
    place_name: str,
    context_label: str,
) -> Dict[str, Any]:
    """
    Translate raw SHAP numerical outputs into a plain-English agronomic
    explanation answering why the prediction matches its estimated level.
    """
    diff = pred - base_val
    pct_shift = (diff / base_val) * 100.0 if base_val else 0.0

    if diff >= 50:
        verdict = f"🌟 High Biomass Season ({pct_shift:+.1f}% Above State Average)"
        verdict_color = "#1b5e20"
        sentiment = "exceptionally favorable"
    elif diff >= -30:
        verdict = f"⚖️ Near-Average Biomass Season ({pct_shift:+.1f}% of Baseline)"
        verdict_color = "#0277bd"
        sentiment = "moderate and balanced"
    else:
        verdict = f"⚠️ Below-Average / Constrained Biomass Season ({pct_shift:.1f}% Below State Average)"
        verdict_color = "#c62828"
        sentiment = "environmentally constrained"

    pos_forces = [r for r in shap_records if r["impact"] > 0]
    neg_forces = [r for r in shap_records if r["impact"] < 0]
    max_impact = max([abs(r["impact"]) for r in shap_records]) if shap_records else 1.0

    pos_explanations = []
    for r in pos_forces[:3]:
        feat = r["key"]
        val = r["val"]
        imp = r["impact"]
        if feat == "mean_temperature_C":
            pos_explanations.append(
                f"🌡️ Moderate Thermal Conditions (Temp = {val}°C): Canopy temperature remained within the optimal vegetative window, adding +{imp:.1f} kg/ha."
            )
        elif feat == "mean_relative_humidity_pct":
            pos_explanations.append(
                f"💧 Adequate Atmospheric Humidity (RH = {val}%): Favorable vapor pressure prevented excessive plant transpiration, contributing +{imp:.1f} kg/ha."
            )
        elif feat == "mean_ndvi":
            pos_explanations.append(
                f"🌿 Vigorous Satellite Greenness (NDVI = {val}): Strong optical chlorophyll signal indicated dense vegetative growth, lifting yield by +{imp:.1f} kg/ha."
            )
        elif feat == "mean_root_zone_soil_wetness":
            pos_explanations.append(
                f"🌱 Root Zone Moisture (Wetness = {val}): Adequate subterranean water aided geocarpic peg penetration and pod filling (+{imp:.1f} kg/ha)."
            )
        elif feat == "annual_precipitation_mm":
            pos_explanations.append(
                f"🌧️ Favorable Rainfall (Precip = {val:.0f} mm): Plentiful precipitation supported continuous crop development (+{imp:.1f} kg/ha)."
            )
        else:
            pos_explanations.append(
                f"✅ {r['feature']} ({val}): Provided a positive vegetative boost of +{imp:.1f} kg/ha."
            )

    neg_explanations = []
    for r in neg_forces[:3]:
        feat = r["key"]
        val = r["val"]
        imp = abs(r["impact"])
        if feat == "mean_temperature_C":
            neg_explanations.append(
                f"🔥 Thermal Stress Penalty (Temp = {val}°C): High heat during flowering and pegging suppressed pod formation, pulling down biomass by -{imp:.1f} kg/ha."
            )
        elif feat == "mean_relative_humidity_pct":
            neg_explanations.append(
                f"💨 Dry Atmospheric Air (RH = {val}%): Subdued relative humidity accelerated moisture loss and crop stress, subtracting -{imp:.1f} kg/ha."
            )
        elif feat == "mean_ndvi":
            neg_explanations.append(
                f"🍂 Sparse Canopy Greenness (NDVI = {val}): Below-average vegetative cover restricted photosynthesis, lowering yield by -{imp:.1f} kg/ha."
            )
        elif feat == "annual_precipitation_mm":
            neg_explanations.append(
                f"☀️ Rainfall Deficit (Precip = {val:.0f} mm): Deficient seasonal rainfall created drought stress during pod enlargement (-{imp:.1f} kg/ha)."
            )
        elif feat == "mean_root_zone_soil_wetness":
            neg_explanations.append(
                f"🏜️ Subsoil Moisture Stress (Wetness = {val}): Inadequate moisture in the root zone hardened soil and hampered pod development (-{imp:.1f} kg/ha)."
            )
        else:
            neg_explanations.append(
                f"⚠️ {r['feature']} ({val}): Imposed an environmental penalty of -{imp:.1f} kg/ha."
            )

    summary_p = (
        f"The AI model estimated {pred:.1f} kg/ha of shell biomass for {place_name} ({context_label}), "
        f"which represents a net shift of {diff:+.1f} kg/ha compared to the state historical baseline of {base_val:.1f} kg/ha. "
        f"The prediction is {sentiment}. "
    )
    if neg_forces and (not pos_forces or abs(neg_forces[0]["impact"]) > pos_forces[0]["impact"]):
        summary_p += f"The primary limiting factor was {neg_forces[0]['feature']}, which dragged the yield down by {neg_forces[0]['impact']:.1f} kg/ha."
    elif pos_forces:
        summary_p += f"The strongest positive catalyst was {pos_forces[0]['feature']}, which lifted the yield by +{pos_forces[0]['impact']:.1f} kg/ha."

    if any(r["key"] == "mean_root_zone_soil_wetness" and r["impact"] < 0 for r in neg_forces):
        recommendation = "💡 Recommendation: Ground moisture was a key bottleneck. Applying supplemental irrigation or organic mulching can preserve root-zone moisture and recover up to 15-25 kg/ha of lost shell biomass."
    elif any(r["key"] == "mean_temperature_C" and r["impact"] < 0 for r in neg_forces):
        recommendation = "💡 Recommendation: Thermal stress reduced pod formation. Shifting sowing dates by 10-14 days to escape peak mid-season temperatures can alleviate heat penalties."
    elif diff > 30:
        recommendation = "💡 Opportunity: Favorable agro-climatic conditions maximized biomass yield. This harvest offers prime potential for commercial briquette aggregation and biochar pyrolysis."
    else:
        recommendation = "💡 Agronomic Note: Conditions aligned closely with historical norms. Standard bioenergy feedstock planning is well supported."

    return {
        "verdict": verdict,
        "verdict_color": verdict_color,
        "summary": summary_p,
        "pos_explanations": pos_explanations,
        "neg_explanations": neg_explanations,
        "max_impact": max_impact,
        "recommendation": recommendation,
        "diff": diff,
        "pct_shift": pct_shift,
    }
