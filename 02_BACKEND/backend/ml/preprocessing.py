"""
Dataset loading, schema validation, district climatology statistics, and baseline lookup.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional, Sequence, Tuple

import pandas as pd

from backend.ml.schemas import DatasetValidationError, FEATURES, TARGET


REQUIRED_DATASET_COLUMNS: Tuple[str, ...] = ("Dist Name", "year", *FEATURES, TARGET)


def validate_dataset_frame(
    df: pd.DataFrame,
    required_columns: Sequence[str] = REQUIRED_DATASET_COLUMNS,
) -> pd.DataFrame:
    """Validate that a loaded biomass dataset is non-empty and matches the expected schema."""
    if df is None or df.empty:
        raise DatasetValidationError("Biomass dataset is empty or could not be loaded.")

    missing_cols = [col for col in required_columns if col not in df.columns]
    if missing_cols:
        raise DatasetValidationError(
            f"Biomass dataset is missing required columns: {missing_cols}"
        )

    numeric_cols = [col for col in ("year", *FEATURES, TARGET) if col in df.columns]
    for col in numeric_cols:
        if df[col].isna().any():
            raise DatasetValidationError(
                f"Biomass dataset contains missing values in column '{col}'."
            )
    return df


def load_dataset(
    data_path: str,
    required_columns: Sequence[str] = REQUIRED_DATASET_COLUMNS,
) -> pd.DataFrame:
    """Read and validate a processed dataset CSV from disk."""
    if not data_path or not os.path.exists(data_path):
        raise DatasetValidationError(f"Dataset file not found: {data_path}")

    df = pd.read_csv(data_path)
    return validate_dataset_frame(df, required_columns=required_columns)


def load_csv_records(csv_path: str) -> List[Dict[str, Any]]:
    """Read an auxiliary CSV file (metrics or global SHAP) into record dictionaries."""
    if not csv_path or not os.path.exists(csv_path):
        return []
    frame = pd.read_csv(csv_path)
    if frame.empty:
        return []
    return frame.to_dict(orient="records")


def compute_district_and_state_stats(
    df: pd.DataFrame,
    features: Sequence[str] = FEATURES,
) -> Tuple[List[str], List[int], Dict[str, Dict[str, float]], Dict[str, float]]:
    """Compute sorted districts, years, district-level means, and state-level means."""
    validate_dataset_frame(df, required_columns=("Dist Name", "year", *features))
    feature_list = list(features)
    districts = sorted(df["Dist Name"].astype(str).unique().tolist())
    years = sorted([int(y) for y in df["year"].unique()], reverse=True)
    district_means = (
        df.groupby("Dist Name")[feature_list].mean().round(3).to_dict(orient="index")
    )
    state_means = df[feature_list].mean().round(3).to_dict()
    return districts, years, district_means, state_means


def synthesize_unarchived_features(
    district: str,
    year: int,
    district_means: Dict[str, Dict[str, float]],
    state_means: Dict[str, float],
) -> Dict[str, float]:
    """Synthesize baseline district agro-climatology with secular thermal drift."""
    base_feats = district_means.get(district, state_means).copy()
    year_drift = (year - 2010) * 0.02
    base_feats["mean_temperature_C"] = round(
        max(18.0, min(38.0, base_feats["mean_temperature_C"] + year_drift)), 2
    )
    return base_feats


def lookup_district_year_features(
    df: pd.DataFrame,
    district: str,
    year: int,
    district_means: Dict[str, Dict[str, float]],
    state_means: Dict[str, float],
    features: Sequence[str] = FEATURES,
) -> Tuple[Dict[str, float], Optional[pd.Series], bool]:
    """
    Resolve features for a (district, year) pair from the historical archive,
    falling back to synthesized secular-drift baseline features if unarchived.
    """
    subset = df[(df["Dist Name"] == district) & (df["year"] == year)]
    if not subset.empty:
        row = subset.iloc[0]
        feat_dict = {f: float(row[f]) for f in features}
        return feat_dict, row, True

    feat_dict = synthesize_unarchived_features(
        district=district,
        year=year,
        district_means=district_means,
        state_means=state_means,
    )
    return feat_dict, None, False
