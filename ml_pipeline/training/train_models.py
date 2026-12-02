"""
Offline model training for the Variance-Reduced Hybrid Ensemble (RF + XGB + ExtraTrees).

Preserves exact production model constructors, hyperparameters, voting weights,
and 80/20 random_state=42 evaluation split while preventing import-time training.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import pickle
import shutil
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor, VotingRegressor
from sklearn.model_selection import train_test_split
from xgboost import XGBRegressor

from backend.ml.evaluation import compute_regression_metrics
from backend.ml.loader import ArtifactInspector
from backend.ml.preprocessing import load_dataset
from ml_pipeline.utilities import DEFAULT_DATASET_PATH, FEATURES, MODELS_DIR, TARGET, ensure_dir


def build_hybrid_ensemble(n_jobs: int = -1) -> VotingRegressor:
    """Instantiate the unweighted-data hybrid ensemble with production hyperparameters."""
    rf_model = RandomForestRegressor(
        n_estimators=300,
        max_depth=None,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=n_jobs,
    )
    xgb_model = XGBRegressor(
        n_estimators=300,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        objective="reg:squarederror",
        random_state=42,
        n_jobs=n_jobs,
    )
    et_model = ExtraTreesRegressor(
        n_estimators=300,
        max_depth=8,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=n_jobs,
    )
    return VotingRegressor(
        estimators=[
            ("random_forest", rf_model),
            ("xgboost", xgb_model),
            ("extra_trees", et_model),
        ],
        weights=[0.25, 0.15, 0.60],
    )


def _backup_if_exists(target_path: Path) -> Optional[Path]:
    if not target_path.exists():
        return None
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_path = target_path.with_suffix(f"{target_path.suffix}.{stamp}.bak")
    shutil.copy2(target_path, backup_path)
    return backup_path


def train_improved_hybrid_model(
    data_path: str | Path = DEFAULT_DATASET_PATH,
    output_dir: str | Path = MODELS_DIR,
    model_filename: str = "hybrid_biomass_model.pkl",
    save_artifacts: bool = True,
    save_metadata: bool = True,
    backup_existing: bool = True,
    verbose: bool = True,
) -> Tuple[VotingRegressor, Any, Dict[str, float]]:
    """
    Train and evaluate the Hybrid Ensemble on an 80/20 split, then fit the deployment
    model on the full dataset and optionally serialize the artifact to ``output_dir``.
    """
    df = load_dataset(str(data_path))
    x_data = df[list(FEATURES)]
    y_data = df[TARGET]

    x_train, x_test, y_train, y_test = train_test_split(
        x_data, y_data, test_size=0.20, random_state=42
    )

    eval_model = build_hybrid_ensemble()
    eval_model.fit(x_train, y_train)
    preds = eval_model.predict(x_test)
    metrics = compute_regression_metrics(y_test, preds)

    if verbose:
        print("=" * 65)
        print("IMPROVED HYBRID MODEL (VARIANCE-REDUCED ENSEMBLE)")
        print("=" * 65)
        print("Architecture: VotingRegressor(weights=[RF=0.25, XGB=0.15, ET=0.60])")
        print(f"MAE:  {metrics['MAE']:.2f} kg/ha")
        print(f"RMSE: {metrics['RMSE']:.2f} kg/ha")
        print(f"R2:   {metrics['R2']:.4f}")
        print(f"MAPE: {metrics['MAPE']:.2f}%")
        print("=" * 65)

    deploy_model = build_hybrid_ensemble()
    deploy_model.fit(x_data, y_data)

    if save_artifacts:
        target_dir = ensure_dir(output_dir)
        model_path = target_dir / model_filename
        if backup_existing:
            _backup_if_exists(model_path)
        with open(model_path, "wb") as handle:
            pickle.dump(deploy_model, handle)

        if save_metadata:
            sha256 = ArtifactInspector.sha256_file(str(model_path))
            meta_payload = {
                "version": sha256[:12],
                "sha256": sha256,
                "trained_at_utc": datetime.now(timezone.utc).isoformat(),
                "dataset_rows": int(len(df)),
                "features": list(FEATURES),
                "target": TARGET,
                "weights": [0.25, 0.15, 0.60],
                "holdout_metrics": metrics,
            }
            meta_path = Path(f"{model_path}.meta.json")
            with open(meta_path, "w", encoding="utf-8") as meta_handle:
                json.dump(meta_payload, meta_handle, indent=2)

        if verbose:
            print(f"Saved improved hybrid model to: {model_path}")

    return deploy_model, preds, metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Train Groundnut Shell Biomass Hybrid Ensemble.")
    parser.add_argument("--data-path", type=Path, default=DEFAULT_DATASET_PATH)
    parser.add_argument("--output-dir", type=Path, default=MODELS_DIR)
    parser.add_argument("--model-filename", type=str, default="hybrid_biomass_model.pkl")
    parser.add_argument("--no-save", action="store_true", help="Run evaluation without overwriting artifacts.")
    parser.add_argument("--no-backup", action="store_true", help="Skip timestamped backup before saving.")
    args = parser.parse_args()

    train_improved_hybrid_model(
        data_path=args.data_path,
        output_dir=args.output_dir,
        model_filename=args.model_filename,
        save_artifacts=not args.no_save,
        backup_existing=not args.no_backup,
    )


if __name__ == "__main__":
    main()
