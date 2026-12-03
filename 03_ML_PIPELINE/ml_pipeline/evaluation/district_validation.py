"""
Leave-One-District-Out (LODO) spatial generalization cross-validation.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict

import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor

from backend.ml.evaluation import compute_regression_metrics
from backend.ml.preprocessing import load_dataset
from ml_pipeline.utilities import DEFAULT_DATASET_PATH, FEATURES, TARGET


def run_district_validation(
    data_path: str | Path = DEFAULT_DATASET_PATH,
    verbose: bool = True,
) -> Dict[str, Dict[str, float]]:
    """Run Leave-One-District-Out validation for Random Forest and XGBoost baselines."""
    df = load_dataset(str(data_path))
    districts = sorted(df["Dist Name"].unique())

    rf_actual, rf_predicted = [], []
    xgb_actual, xgb_predicted = [], []

    for test_district in districts:
        train = df[df["Dist Name"] != test_district]
        test = df[df["Dist Name"] == test_district]

        x_train, y_train = train[list(FEATURES)], train[TARGET]
        x_test, y_test = test[list(FEATURES)], test[TARGET]

        rf = RandomForestRegressor(
            n_estimators=300,
            random_state=42,
            min_samples_leaf=2,
            n_jobs=-1,
        )
        rf.fit(x_train, y_train)
        rf_pred = rf.predict(x_test)
        rf_actual.extend(y_test.tolist())
        rf_predicted.extend(rf_pred.tolist())

        xgb = XGBRegressor(
            n_estimators=300,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            objective="reg:squarederror",
            random_state=42,
            n_jobs=-1,
        )
        xgb.fit(x_train, y_train)
        xgb_pred = xgb.predict(x_test)
        xgb_actual.extend(y_test.tolist())
        xgb_predicted.extend(xgb_pred.tolist())

        if verbose:
            print(f"Test district: {test_district:20s} Rows: {len(test)}")

    summary = {
        "Random Forest": compute_regression_metrics(rf_actual, rf_predicted),
        "XGBoost": compute_regression_metrics(xgb_actual, xgb_predicted),
    }

    if verbose:
        for name, metrics in summary.items():
            print(
                f"{name:15s} | MAE={metrics['MAE']:.2f} | "
                f"RMSE={metrics['RMSE']:.2f} | R2={metrics['R2']:.4f}"
            )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Leave-one-district-out spatial validation.")
    parser.add_argument("--data-path", type=Path, default=DEFAULT_DATASET_PATH)
    args = parser.parse_args()
    run_district_validation(data_path=args.data_path)


if __name__ == "__main__":
    main()
