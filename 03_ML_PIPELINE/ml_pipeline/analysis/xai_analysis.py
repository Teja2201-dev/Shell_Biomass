"""
Offline TreeSHAP global and local district explanation artifact generator.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import RandomForestRegressor

from backend.ml.preprocessing import load_dataset
from ml_pipeline.utilities import (
    DEFAULT_DATASET_PATH,
    FEATURES,
    FEATURE_NAMES,
    OUTPUTS_DIR,
    TARGET,
    ensure_dir,
)

SHORT_FEATURE_LABELS = {
    "mean_temperature_C": "Mean Temp (C)",
    "mean_relative_humidity_pct": "Relative Humidity (%)",
    "mean_root_zone_soil_wetness": "Root Zone Soil Moisture",
    "annual_precipitation_mm": "Annual Precipitation (mm)",
    "mean_ndvi": "Mean NDVI (Vegetation)",
    "mean_evi": "Mean EVI (Canopy)",
    "ndvi_std": "NDVI Std Dev (Variability)",
    "evi_std": "EVI Std Dev (Variability)",
    "valid_observations": "Valid Satellite Obs Count",
}


def run_xai_analysis(
    district_to_explain: str = "Ananthapur",
    year_to_explain: int = 2017,
    data_path: str | Path = DEFAULT_DATASET_PATH,
    output_dir: str | Path = OUTPUTS_DIR,
    save_outputs: bool = True,
    verbose: bool = True,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Fit surrogate RandomForest for TreeSHAP global/local visual and CSV generation."""
    df = load_dataset(str(data_path))
    x_data = df[list(FEATURES)]
    y_data = df[TARGET]

    model = RandomForestRegressor(
        n_estimators=150,
        random_state=42,
        min_samples_leaf=2,
        n_jobs=-1,
    )
    model.fit(x_data, y_data)

    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(x_data)
    base_val = explainer.expected_value
    if isinstance(base_val, np.ndarray):
        base_val = float(base_val[0])
    else:
        base_val = float(base_val)

    mean_abs_shap = np.abs(shap_values).mean(axis=0)
    labels = {k: SHORT_FEATURE_LABELS.get(k, FEATURE_NAMES[k]) for k in FEATURES}
    global_imp_df = pd.DataFrame(
        {
            "Feature": [labels[f] for f in FEATURES],
            "Feature_Key": list(FEATURES),
            "Mean_Abs_SHAP_Impact": mean_abs_shap,
        }
    ).sort_values("Mean_Abs_SHAP_Impact", ascending=False)

    sample_mask = (df["Dist Name"] == district_to_explain) & (df["year"] == year_to_explain)
    if not sample_mask.any():
        sample_idx = 0
        actual_dist = str(df.iloc[0]["Dist Name"])
        actual_yr = int(df.iloc[0]["year"])
    else:
        sample_idx = int(df[sample_mask].index[0])
        actual_dist = district_to_explain
        actual_yr = year_to_explain

    sample_x = x_data.iloc[sample_idx]
    sample_shap = shap_values[sample_idx]
    actual_pred = float(model.predict(pd.DataFrame([sample_x], columns=list(FEATURES)))[0])

    local_df = pd.DataFrame(
        {
            "Feature": [labels[f] for f in FEATURES],
            "Input_Value": sample_x.values,
            "SHAP_Contribution": sample_shap,
        }
    ).sort_values("SHAP_Contribution", key=abs, ascending=False)

    if verbose:
        print("=" * 80)
        print("         STEP 8: EXPLAINABLE AI (XAI) ANALYSIS VIA SHAP")
        print("=" * 80)
        print(f"Base Expected Biomass : {base_val:.2f} kg/ha | Local {actual_dist} ({actual_yr}): {actual_pred:.2f} kg/ha")
        print(global_imp_df.to_string(index=False))

    if save_outputs:
        target_dir = ensure_dir(output_dir)
        csv_out = target_dir / "shap_detailed_analysis.csv"
        global_plot = target_dir / "xai_global_feature_importance.png"
        local_plot = target_dir / "xai_local_district_explanation.png"

        global_imp_df.to_csv(csv_out, index=False)

        fig_global = plt.figure(figsize=(9, 5.5))
        y_pos = np.arange(len(global_imp_df))
        plt.barh(y_pos, global_imp_df["Mean_Abs_SHAP_Impact"], color="#2E7D32", edgecolor="black", alpha=0.85)
        plt.yticks(y_pos, global_imp_df["Feature"], fontsize=10)
        plt.gca().invert_yaxis()
        plt.xlabel("Mean |SHAP Value| (Impact on Biomass Yield in kg/ha)", fontsize=11)
        plt.title("XAI Global Feature Importance (TreeSHAP Analysis)", fontsize=13, fontweight="bold")
        plt.grid(axis="x", linestyle="--", alpha=0.5)
        plt.tight_layout()
        plt.savefig(global_plot, dpi=300, bbox_inches="tight")
        plt.close(fig_global)

        fig_local = plt.figure(figsize=(10, 6))
        bar_colors = ["#4CAF50" if v >= 0 else "#E53935" for v in local_df["SHAP_Contribution"]]
        y_pos_local = np.arange(len(local_df))
        plt.barh(y_pos_local, local_df["SHAP_Contribution"], color=bar_colors, edgecolor="black", alpha=0.85)
        plt.yticks(
            y_pos_local,
            [f"{f} = {val:.1f}" for f, val in zip(local_df["Feature"], local_df["Input_Value"])],
            fontsize=10,
        )
        plt.axvline(0, color="black", linestyle="--", linewidth=1.2)
        plt.gca().invert_yaxis()
        plt.xlabel("SHAP Value (Contribution to Prediction in kg/ha)", fontsize=11)
        plt.title(
            f"XAI Local Explanation: {actual_dist} ({actual_yr})\n"
            "[Green = Increased Biomass, Red = Decreased Biomass]",
            fontsize=12,
            fontweight="bold",
        )
        plt.grid(axis="x", linestyle="--", alpha=0.5)
        plt.tight_layout()
        plt.savefig(local_plot, dpi=300, bbox_inches="tight")
        plt.close(fig_local)

    return global_imp_df, local_df


def main() -> None:
    parser = argparse.ArgumentParser(description="Run offline TreeSHAP global/local analysis.")
    parser.add_argument("--district", type=str, default="Ananthapur")
    parser.add_argument("--year", type=int, default=2017)
    parser.add_argument("--data-path", type=Path, default=DEFAULT_DATASET_PATH)
    parser.add_argument("--output-dir", type=Path, default=OUTPUTS_DIR)
    parser.add_argument("--no-save", action="store_true")
    args = parser.parse_args()

    run_xai_analysis(
        district_to_explain=args.district,
        year_to_explain=args.year,
        data_path=args.data_path,
        output_dir=args.output_dir,
        save_outputs=not args.no_save,
    )


if __name__ == "__main__":
    main()
