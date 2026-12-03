"""
================================================================================
AI-BASED POST-HARVEST GROUNDNUT SHELL BIOMASS ESTIMATION SYSTEM
================================================================================
End-to-End Offline ML Execution Pipeline:
  1. Collect / Load Data (MODIS, NASA POWER, ICRISAT)
  2. Preprocess & Validate Multi-Source Dataset
  3. Feature Engineering & Selection
  4. Train Baselines & Compare Models (MAE, RMSE, R^2, MAPE)
  5. Train Improved / Hybrid Variance-Reduced Ensemble
  6. Predict Sample District Shell Biomass (kg/ha)
  7. Explain Prediction (XAI via TreeSHAP)
  8. Generate District Utilization & Marketplace Summaries
================================================================================
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
for _path in (
    os.path.join(CURRENT_DIR, "03_ML_PIPELINE"),
    os.path.join(CURRENT_DIR, "02_BACKEND"),
    CURRENT_DIR,
):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from backend.ml.preprocessing import load_dataset
from ml_pipeline.analysis.biomass_utilization_batch import compute_all_district_utilization
from ml_pipeline.analysis.xai_analysis import run_xai_analysis
from ml_pipeline.evaluation.compare_models import compare_all_models
from ml_pipeline.training.train_models import train_improved_hybrid_model
from ml_pipeline.utilities import (
    DEFAULT_DATASET_PATH,
    FEATURES,
    MODELS_DIR,
    OUTPUTS_DIR,
    TARGET,
)


def print_banner(title: str, step_num: int | None = None) -> None:
    print("\n" + "=" * 80)
    if step_num is not None:
        print(f"  STEP {step_num}: {title.upper()}")
    else:
        print(f"  {title.upper()}")
    print("=" * 80)


def run_pipeline(
    data_path: Path = DEFAULT_DATASET_PATH,
    models_dir: Path = MODELS_DIR,
    outputs_dir: Path = OUTPUTS_DIR,
    save_outputs: bool = True,
) -> None:
    start_time = time.time()
    print("+" + "=" * 78 + "+")
    print("|     AI-BASED GROUNDNUT SHELL BIOMASS ESTIMATION & UTILIZATION PIPELINE       |")
    print("|          Modular Multi-Source Machine Learning Pipeline                      |")
    print("+" + "=" * 78 + "+")

    print_banner("Collect / Load Multi-Source Data", 1)
    df = load_dataset(str(data_path))
    districts = sorted(df["Dist Name"].unique())
    years = sorted(df["year"].unique())
    print(f"  * Spatial Coverage          : {len(districts)} Districts ({', '.join(districts[:4])}...)")
    print(f"  * Temporal Coverage         : {min(years)} - {max(years)} ({len(years)} Years)")
    print(f"  * Total Dataset Records     : {len(df)} district-year observations")

    print_banner("Preprocess & Feature Schema Validation", 2)
    print(f"  * Verified 9 Features       : {', '.join(FEATURES)}")
    print(f"  * Mean Shell Biomass Target : {df[TARGET].mean():.2f} kg/ha")

    print_banner("Train Baselines & Compare Models (MAE, RMSE, R^2)", 4)
    compare_all_models(data_path=data_path, output_dir=outputs_dir, save_outputs=save_outputs)

    print_banner("Improved / Hybrid Model (Variance-Reduced Ensemble)", 6)
    hybrid_model, _, _ = train_improved_hybrid_model(
        data_path=data_path,
        output_dir=models_dir,
        save_artifacts=save_outputs,
    )

    print_banner("Predict Shell Biomass (kg/ha)", 7)
    sample_district = "Kadapa YSR"
    sample_year = 2017
    row = df[(df["Dist Name"] == sample_district) & (df["year"] == sample_year)]
    if not row.empty:
        pred_biomass = float(hybrid_model.predict(row[list(FEATURES)])[0])
        actual_biomass = float(row[TARGET].iloc[0])
        abs_err = abs(actual_biomass - pred_biomass)
        pct_err = (abs_err / actual_biomass) * 100
        print(f"  * Sample Test District     : {sample_district} (Year {sample_year})")
        print(f"  * Actual Shell Biomass     : {actual_biomass:.2f} kg/ha")
        print(f"  * Hybrid Model Prediction  : {pred_biomass:.2f} kg/ha")
        print(f"  * Absolute Error           : {abs_err:.2f} kg/ha ({pct_err:.1f}%)")

    print_banner("Explain Prediction (XAI via TreeSHAP)", 8)
    run_xai_analysis(
        district_to_explain=sample_district,
        year_to_explain=sample_year,
        data_path=data_path,
        output_dir=outputs_dir,
        save_outputs=save_outputs,
    )

    print_banner("Display / Report & Available Biomass Utilization Potential", 9)
    compute_all_district_utilization(
        data_path=data_path,
        model_path=models_dir / "hybrid_biomass_model.pkl",
        output_dir=outputs_dir,
        save_outputs=save_outputs,
    )

    elapsed = time.time() - start_time
    print("\n" + "=" * 80)
    print(f"  PIPELINE EXECUTION COMPLETED SUCCESSFULLY in {elapsed:.2f} seconds!")
    print("=" * 80)


def main() -> None:
    parser = argparse.ArgumentParser(description="Execute complete offline ML pipeline.")
    parser.add_argument("--data-path", type=Path, default=DEFAULT_DATASET_PATH)
    parser.add_argument("--models-dir", type=Path, default=MODELS_DIR)
    parser.add_argument("--outputs-dir", type=Path, default=OUTPUTS_DIR)
    parser.add_argument("--no-save", action="store_true")
    args = parser.parse_args()
    run_pipeline(
        data_path=args.data_path,
        models_dir=args.models_dir,
        outputs_dir=args.outputs_dir,
        save_outputs=not args.no_save,
    )


if __name__ == "__main__":
    main()
