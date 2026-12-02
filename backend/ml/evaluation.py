"""
Reusable regression evaluation metrics shared across tests and offline pipelines.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List

import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def compute_regression_metrics(
    y_true: Iterable[float],
    y_pred: Iterable[float],
) -> Dict[str, float]:
    """Compute MAE, RMSE, R2, and MAPE (in %) matching existing benchmark definitions."""
    true_arr = np.asarray(list(y_true), dtype=float)
    pred_arr = np.asarray(list(y_pred), dtype=float)

    if true_arr.size == 0 or pred_arr.size == 0 or true_arr.shape != pred_arr.shape:
        raise ValueError("y_true and y_pred must be non-empty sequences of equal length.")

    mae = float(mean_absolute_error(true_arr, pred_arr))
    rmse = float(np.sqrt(mean_squared_error(true_arr, pred_arr)))
    r2 = float(r2_score(true_arr, pred_arr))

    safe_true = np.where(true_arr == 0.0, np.finfo(float).eps, true_arr)
    mape = float(np.mean(np.abs((true_arr - pred_arr) / safe_true)) * 100.0)

    return {
        "MAE": mae,
        "RMSE": rmse,
        "R2": r2,
        "MAPE": mape,
    }


def evaluate_estimator(
    name: str,
    model: Any,
    x_test: Any,
    y_test: Iterable[float],
) -> Dict[str, Any]:
    """Predict with a fitted estimator and return its regression metric record."""
    predictions = model.predict(x_test)
    metrics = compute_regression_metrics(y_test, predictions)
    return {
        "Model": name,
        "MAE": metrics["MAE"],
        "RMSE": metrics["RMSE"],
        "R2": metrics["R2"],
        "MAPE (%)": metrics["MAPE"],
    }


def evaluate_model_suite(
    models: Dict[str, Any],
    x_test: Any,
    y_test: Iterable[float],
) -> List[Dict[str, Any]]:
    """Evaluate a mapping of named fitted estimators on a shared test split."""
    return [
        evaluate_estimator(name=name, model=estimator, x_test=x_test, y_test=y_test)
        for name, estimator in models.items()
    ]
