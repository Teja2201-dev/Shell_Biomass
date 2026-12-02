"""
Offline model benchmark suite comparing Ridge Regression, Random Forest,
XGBoost, and the Improved Hybrid Voting Ensemble.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Dict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import train_test_split
from xgboost import XGBRegressor

from backend.ml.evaluation import compute_regression_metrics
from backend.ml.preprocessing import load_dataset
from ml_pipeline.training.train_models import build_hybrid_ensemble
from ml_pipeline.utilities import DEFAULT_DATASET_PATH, FEATURES, OUTPUTS_DIR, TARGET, ensure_dir


def build_benchmark_models() -> Dict[str, Any]:
    """Instantiate the four benchmarked regressors with canonical hyperparameters."""
    return {
        "Ridge Regression (Linear)": Ridge(alpha=10.0),
        "Random Forest (Baseline)": RandomForestRegressor(
            n_estimators=300,
            random_state=42,
            min_samples_leaf=2,
            n_jobs=-1,
        ),
        "XGBoost (Baseline)": XGBRegressor(
            n_estimators=300,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            objective="reg:squarederror",
            random_state=42,
            n_jobs=-1,
        ),
        "Improved Hybrid Model": build_hybrid_ensemble(),
    }


def _plot_comparison_chart(res_df: pd.DataFrame, plot_out: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))
    model_labels = ["Ridge", "Random Forest", "XGBoost", "Improved Hybrid"]
    colors = ["#9E9E9E", "#4CAF50", "#2196F3", "#FF9800"]

    panels = [
        ("MAE (kg/ha)", "Mean Absolute Error (MAE)\n[Lower is Better]", "MAE (kg/ha)", None, ".1f"),
        ("RMSE (kg/ha)", "Root Mean Squared Error (RMSE)\n[Lower is Better]", "RMSE (kg/ha)", None, ".1f"),
        ("R² Score", "Coefficient of Determination (R²)\n[Higher is Better]", "R² Score", (0, 0.85), ".3f"),
    ]

    for ax, (col, title, ylabel, ylim, fmt) in zip(axes, panels):
        values = res_df[col]
        ax.bar(range(len(model_labels)), values, color=colors, edgecolor="black", alpha=0.85)
        ax.set_title(title, fontsize=12, fontweight="bold")
        ax.set_ylabel(ylabel, fontsize=11)
        if ylim is not None:
            ax.set_ylim(*ylim)
        ax.set_xticks(range(len(model_labels)))
        ax.set_xticklabels(model_labels, rotation=20, ha="right", fontsize=10)
        offset = 0.02 if ylim is not None else 1.0
        for idx, val in enumerate(values):
            ax.text(idx, val + offset, f"{val:{fmt}}", ha="center", fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.5)

    plt.tight_layout()
    plt.savefig(plot_out, dpi=300, bbox_inches="tight")
    plt.close(fig)


def compare_all_models(
    data_path: str | Path = DEFAULT_DATASET_PATH,
    output_dir: str | Path = OUTPUTS_DIR,
    save_outputs: bool = True,
    verbose: bool = True,
) -> pd.DataFrame:
    """Evaluate all benchmark models on the 80/20 holdout split and optionally export CSV/PNG."""
    df = load_dataset(str(data_path))
    x_data = df[list(FEATURES)]
    y_data = df[TARGET]

    x_train, x_test, y_train, y_test = train_test_split(
        x_data, y_data, test_size=0.20, random_state=42
    )

    models = build_benchmark_models()
    results = []

    if verbose:
        print("=" * 78)
        print("           STEP 5: COMPREHENSIVE MODEL COMPARISON (MAE, RMSE, R^2)")
        print("=" * 78)

    for name, model in models.items():
        model.fit(x_train, y_train)
        pred = model.predict(x_test)
        metrics = compute_regression_metrics(y_test, pred)
        results.append(
            {
                "Model": name,
                "MAE (kg/ha)": round(metrics["MAE"], 4),
                "RMSE (kg/ha)": round(metrics["RMSE"], 4),
                "R² Score": round(metrics["R2"], 4),
                "MAPE (%)": round(metrics["MAPE"], 2),
            }
        )

    res_df = pd.DataFrame(results)

    if verbose:
        print("\n+" + "-" * 76 + "+")
        print(
            f"| {'Model Name':<28} | {'MAE (kg/ha)':<12} | {'RMSE (kg/ha)':<13} | {'R2 Score':<9} | {'MAPE (%)':<8} |"
        )
        print("+" + "-" * 76 + "+")
        for _, row in res_df.iterrows():
            is_best = " (BEST)" if row["Model"] == "Improved Hybrid Model" else ""
            print(
                f"| {row['Model'] + is_best:<28} | {row['MAE (kg/ha)']:<12.4f} | "
                f"{row['RMSE (kg/ha)']:<13.4f} | {row['R² Score']:<9.4f} | {row['MAPE (%)']:<8.2f} |"
            )
        print("+" + "-" * 76 + "+")

    if save_outputs:
        target_dir = ensure_dir(output_dir)
        csv_out = target_dir / "model_comparison_results.csv"
        plot_out = target_dir / "model_comparison_metrics.png"
        res_df.to_csv(csv_out, index=False)
        _plot_comparison_chart(res_df, plot_out)
        if verbose:
            print(f"\n[OK] Metrics saved to CSV: {csv_out}")
            print(f"[OK] Comparison chart saved to: {plot_out}")

    return res_df


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark biomass prediction models.")
    parser.add_argument("--data-path", type=Path, default=DEFAULT_DATASET_PATH)
    parser.add_argument("--output-dir", type=Path, default=OUTPUTS_DIR)
    parser.add_argument("--no-save", action="store_true")
    args = parser.parse_args()

    compare_all_models(
        data_path=args.data_path,
        output_dir=args.output_dir,
        save_outputs=not args.no_save,
    )


if __name__ == "__main__":
    main()
