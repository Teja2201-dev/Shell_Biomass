"""
Offline multi-source dataset preparation (ICRISAT + NASA POWER + MODIS MOD13Q1).

Replaces top-level execution in legacy scripts with import-safe functions and a CLI
entry point under ``if __name__ == '__main__'``.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from ml_pipeline.utilities import (
    DEFAULT_DATASET_PATH,
    DEFAULT_ICRISAT_PATH,
    DEFAULT_MERGED_PATH,
    DEFAULT_MODIS_PATH,
    DEFAULT_NASA_PATH,
    TARGET,
    ensure_dir,
)

SHELL_BIOMASS_POD_RATIO = 0.20


def merge_multisource_datasets(
    icrisat_path: str | Path = DEFAULT_ICRISAT_PATH,
    nasa_path: str | Path = DEFAULT_NASA_PATH,
    modis_path: str | Path = DEFAULT_MODIS_PATH,
    output_path: str | Path | None = DEFAULT_MERGED_PATH,
) -> pd.DataFrame:
    """Harmonize and inner-join ICRISAT, NASA POWER, and MODIS annual district tables."""
    icrisat = pd.read_csv(icrisat_path)
    nasa = pd.read_csv(nasa_path)
    modis = pd.read_csv(modis_path)

    icrisat["year"] = icrisat["Year"].astype(int)
    nasa["year"] = nasa["year"].astype(int)
    modis["year"] = modis["year"].astype(int)

    icrisat["Dist Name"] = icrisat["Dist Name"].astype(str)
    nasa["Dist Name"] = nasa["Dist Name"].astype(str)
    modis["Dist Name"] = modis["Dist Name"].astype(str)

    icrisat = icrisat[
        [
            "Dist Code",
            "year",
            "State Code",
            "State Name",
            "Dist Name",
            "GROUNDNUT AREA (1000 ha)",
            "GROUNDNUT PRODUCTION (1000 tons)",
            "GROUNDNUT YIELD (Kg per ha)",
        ]
    ]

    df = pd.merge(icrisat, nasa, on=["Dist Name", "year"], how="inner")
    df = pd.merge(df, modis, on=["Dist Name", "year"], how="inner")
    df = df.rename(
        columns={
            "GROUNDNUT AREA (1000 ha)": "Groundnut Area",
            "GROUNDNUT PRODUCTION (1000 tons)": "Groundnut Production",
            "GROUNDNUT YIELD (Kg per ha)": "Groundnut Yield",
        }
    )
    df = df.sort_values(["Dist Name", "year"]).reset_index(drop=True)

    if output_path is not None:
        out_path = Path(output_path)
        ensure_dir(out_path.parent)
        df.to_csv(out_path, index=False)

    return df


def create_biomass_target(
    merged_df: pd.DataFrame | None = None,
    merged_path: str | Path = DEFAULT_MERGED_PATH,
    output_path: str | Path | None = DEFAULT_DATASET_PATH,
    shell_ratio: float = SHELL_BIOMASS_POD_RATIO,
) -> pd.DataFrame:
    """Compute derived post-harvest groundnut shell biomass target (20% of pod yield)."""
    df = merged_df.copy() if merged_df is not None else pd.read_csv(merged_path)
    df[TARGET] = df["Groundnut Yield"] * shell_ratio

    if output_path is not None:
        out_path = Path(output_path)
        ensure_dir(out_path.parent)
        df.to_csv(out_path, index=False)

    return df


def prepare_training_dataset(
    icrisat_path: str | Path = DEFAULT_ICRISAT_PATH,
    nasa_path: str | Path = DEFAULT_NASA_PATH,
    modis_path: str | Path = DEFAULT_MODIS_PATH,
    merged_output_path: str | Path | None = DEFAULT_MERGED_PATH,
    dataset_output_path: str | Path | None = DEFAULT_DATASET_PATH,
) -> pd.DataFrame:
    """Run full multi-source merge followed by shell biomass target generation."""
    merged_df = merge_multisource_datasets(
        icrisat_path=icrisat_path,
        nasa_path=nasa_path,
        modis_path=modis_path,
        output_path=merged_output_path,
    )
    return create_biomass_target(
        merged_df=merged_df,
        output_path=dataset_output_path,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare multi-source groundnut biomass dataset.")
    parser.add_argument("--icrisat", type=Path, default=DEFAULT_ICRISAT_PATH)
    parser.add_argument("--nasa", type=Path, default=DEFAULT_NASA_PATH)
    parser.add_argument("--modis", type=Path, default=DEFAULT_MODIS_PATH)
    parser.add_argument("--merged-out", type=Path, default=DEFAULT_MERGED_PATH)
    parser.add_argument("--dataset-out", type=Path, default=DEFAULT_DATASET_PATH)
    args = parser.parse_args()

    df = prepare_training_dataset(
        icrisat_path=args.icrisat,
        nasa_path=args.nasa,
        modis_path=args.modis,
        merged_output_path=args.merged_out,
        dataset_output_path=args.dataset_out,
    )
    print(f"Prepared dataset: {len(df)} rows, {len(df.columns)} columns -> {args.dataset_out}")


if __name__ == "__main__":
    main()
