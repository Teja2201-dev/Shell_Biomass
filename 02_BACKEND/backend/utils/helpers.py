"""
Reusable domain and presentation helper functions.

ML-specific scenario adjustment, unarchived feature synthesis, and SHAP
narrative helpers delegate to ``backend.ml`` as the single source of truth
while preserving public import paths for existing callers and tests.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List

from backend.ml.explainer import generate_shap_narrative
from backend.ml.feature_engineering import apply_scenario_adjustments
from backend.ml.preprocessing import synthesize_unarchived_features

if TYPE_CHECKING:
    import pandas as pd


def compute_shap_attributions(
    explainer: Any,
    input_df: pd.DataFrame,
    feature_vals: Dict[str, float],
    features: List[str],
    feature_names: Dict[str, str],
) -> List[Dict[str, Any]]:
    """Compute sorted TreeSHAP attribution records for a single prediction vector."""
    if hasattr(explainer, "compute_attributions"):
        return explainer.compute_attributions(input_df, feature_vals)

    shap_values = explainer.shap_values(input_df)[0]
    max_imp = max([abs(v) for v in shap_values]) if len(shap_values) > 0 else 1.0
    if max_imp == 0:
        max_imp = 1.0

    records = []
    for feat, impact in zip(features, shap_values):
        records.append(
            {
                "feature": feature_names[feat],
                "key": feat,
                "val": round(float(feature_vals[feat]), 2),
                "impact": float(impact),
                "rel_pct": round(abs(float(impact)) / max_imp * 100.0, 1),
            }
        )
    records.sort(key=lambda x: abs(x["impact"]), reverse=True)
    return records


def build_historical_records(df: pd.DataFrame, target: str) -> List[Dict[str, Any]]:
    """Build sorted historical observation table rows for display and client filtering."""
    records = []
    for _, row in df.sort_values(by=["Dist Name", "year"], ascending=[True, False]).iterrows():
        records.append(
            {
                "district": str(row["Dist Name"]),
                "year": int(row["year"]),
                "area": round(float(row["Groundnut Area"]), 1),
                "production": round(float(row["Groundnut Production"]), 1),
                "pod_yield": round(float(row["Groundnut Yield"]), 1),
                "shell_biomass": round(float(row[target]), 1),
                "temp": round(float(row["mean_temperature_C"]), 1),
                "humidity": round(float(row["mean_relative_humidity_pct"]), 1),
                "rainfall": round(float(row["annual_precipitation_mm"]), 1),
                "ndvi": round(float(row["mean_ndvi"]), 3),
                "soil_wetness": round(float(row["mean_root_zone_soil_wetness"]), 3),
            }
        )
    return records


__all__ = [
    "apply_scenario_adjustments",
    "build_historical_records",
    "compute_shap_attributions",
    "generate_shap_narrative",
    "synthesize_unarchived_features",
]
