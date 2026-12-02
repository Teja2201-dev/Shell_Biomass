"""
Feature-group ablation study quantifying incremental predictive contribution of
weather, MODIS vegetation indices, canopy dynamics, and quality observations.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split

from backend.ml.evaluation import compute_regression_metrics
from backend.ml.preprocessing import load_dataset
from ml_pipeline.utilities import DEFAULT_DATASET_PATH, OUTPUTS_DIR, TARGET, ensure_dir

FEATURE_SETS: Dict[str, List[str]] = {
    "Weather Only": [
        "mean_temperature_C",
        "mean_relative_humidity_pct",
        "mean_root_zone_soil_wetness",
        "annual_precipitation_mm",
    ],
    "Weather + NDVI/EVI": [
        "mean_temperature_C",
        "mean_relative_humidity_pct",
        "mean_root_zone_soil_wetness",
        "annual_precipitation_mm",
        "mean_ndvi",
        "mean_evi",
    ],
    "Weather + Vegetation Variability": [
        "mean_temperature_C",
        "mean_relative_humidity_pct",
        "mean_root_zone_soil_wetness",
        "annual_precipitation_mm",
        "mean_ndvi",
        "mean_evi",
        "ndvi_std",
        "evi_std",
    ],
    "All Features": [
        "mean_temperature_C",
        "mean_relative_humidity_pct",
        "mean_root_zone_soil_wetness",
        "annual_precipitation_mm",
        "mean_ndvi",
        "mean_evi",
        "ndvi_std",
        "evi_std",
        "valid_observations",
    ],
}


def run_ablation_study(
    data_path: str | Path = DEFAULT_DATASET_PATH,
    output_dir: str | Path = OUTPUTS_DIR,
    save_outputs: bool = True,
    verbose: bool = True,
) -> pd.DataFrame:
    """Evaluate Random Forest across incremental feature subsets."""
    df = load_dataset(str(data_path))
    y_data = df[TARGET]

    results = []
    for name, features in FEATURE_SETS.items():
        x_data = df[features]
        x_train, x_test, y_train, y_test = train_test_split(
            x_data, y_data, test_size=0.20, random_state=42
        )
        model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
        model.fit(x_train, y_train)
        preds = model.predict(x_test)
        metrics = compute_regression_metrics(y_test, preds)
        results.append(
            {
                "Feature Set": name,
                "Features": len(features),
                "MAE": metrics["MAE"],
                "RMSE": metrics["RMSE"],
                "R2": metrics["R2"],
            }
        )

    result_df = pd.DataFrame(results)

    if verbose:
        print("=" * 40)
        print("ABLATION STUDY RESULTS")
        print("=" * 40)
        print(result_df.to_string(index=False))

    if save_outputs:
        target_dir = ensure_dir(output_dir)
        csv_out = target_dir / "ablation_study_results.csv"
        plot_out = target_dir / "ablation_r2_comparison.png"
        result_df.to_csv(csv_out, index=False)

        fig = plt.figure(figsize=(9, 6))
        plt.bar(result_df["Feature Set"], result_df["R2"])
        plt.ylabel("R2 Score")
        plt.xlabel("Feature Set")
        plt.title("Ablation Study: R2 Comparison")
        plt.xticks(rotation=20, ha="right")
        plt.tight_layout()
        plt.savefig(plot_out, dpi=300, bbox_inches="tight")
        plt.close(fig)

    return result_df


def main() -> None:
    parser = argparse.ArgumentParser(description="Run feature-group ablation study.")
    parser.add_argument("--data-path", type=Path, default=DEFAULT_DATASET_PATH)
    parser.add_argument("--output-dir", type=Path, default=OUTPUTS_DIR)
    parser.add_argument("--no-save", action="store_true")
    args = parser.parse_args()
    run_ablation_study(
        data_path=args.data_path,
        output_dir=args.output_dir,
        save_outputs=not args.no_save,
    )


if __name__ == "__main__":
    main()
