"""
Centralized configuration, exceptions, and explicit SQL identifier allowlists.

Prepared with engine/DSN abstractions so PostgreSQL can be supported in a later
deployment phase while using SQLite3 cleanly in the current phase.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Dict, Tuple

from backend.config import PROJECT_ROOT

DEFAULT_DB_PATH = os.path.join(PROJECT_ROOT, "data", "database", "groundnut_biomass.db")
DEFAULT_DB_ENGINE = "sqlite"

CSV_DATASET = os.path.join(PROJECT_ROOT, "data", "processed", "groundnut_biomass_dataset_2000_2017.csv")
CSV_COMPARISON = os.path.join(PROJECT_ROOT, "outputs", "model_comparison_results.csv")
CSV_UTILIZATION = os.path.join(PROJECT_ROOT, "outputs", "district_biomass_utilization_summary.csv")
CSV_SHAP = os.path.join(PROJECT_ROOT, "outputs", "shap_detailed_analysis.csv")


class DatabaseError(RuntimeError):
    """Base error for database operations."""


class DatabaseConnectionError(DatabaseError):
    """Raised when opening or configuring a database connection fails."""


class DatabaseValidationError(DatabaseError, ValueError):
    """Raised when a table name, column identifier, or input parameter is invalid."""


class MigrationError(DatabaseError):
    """Raised when applying or inspecting database migrations fails."""


@dataclass(frozen=True)
class DatabaseConfig:
    """Dialect-agnostic connection settings defaulting to local SQLite storage."""

    db_path: str = DEFAULT_DB_PATH
    engine: str = DEFAULT_DB_ENGINE
    timeout_seconds: float = 30.0
    enable_foreign_keys: bool = True

    @classmethod
    def resolve(cls, db_path: str | None = None, engine: str | None = None) -> "DatabaseConfig":
        resolved_path = db_path or os.environ.get("DATABASE_PATH") or DEFAULT_DB_PATH
        resolved_engine = (engine or os.environ.get("DATABASE_ENGINE") or DEFAULT_DB_ENGINE).lower()
        return cls(db_path=resolved_path, engine=resolved_engine)


DOMAIN_TABLES: Tuple[str, ...] = (
    "districts",
    "biomass_observations",
    "model_benchmarks",
    "industrial_off_takers",
    "district_utilization_summaries",
    "shap_feature_attributions",
    "confirmed_offtake_deals",
)

ALLOWED_TABLES: frozenset[str] = frozenset(DOMAIN_TABLES)

TABLE_COLUMNS: Dict[str, Tuple[str, ...]] = {
    "districts": (
        "id",
        "dist_code",
        "dist_name",
        "state_name",
        "region",
        "latitude",
        "longitude",
        "created_at",
    ),
    "biomass_observations": (
        "id",
        "dist_id",
        "dist_name",
        "year",
        "groundnut_area_thousand_ha",
        "groundnut_production_thousand_tonnes",
        "groundnut_pod_yield_kg_ha",
        "estimated_shell_biomass_kg_ha",
        "total_shell_biomass_tonnes",
        "mean_temperature_c",
        "mean_relative_humidity_pct",
        "mean_root_zone_soil_wetness",
        "annual_precipitation_mm",
        "mean_ndvi",
        "mean_evi",
        "ndvi_std",
        "evi_std",
        "valid_observations",
        "created_at",
    ),
    "model_benchmarks": (
        "id",
        "model_name",
        "mae_kg_ha",
        "rmse_kg_ha",
        "r2_score",
        "mape_pct",
        "is_best_model",
        "notes",
        "evaluated_at",
    ),
    "industrial_off_takers": (
        "id",
        "name",
        "category",
        "sub_category",
        "district",
        "location",
        "latitude",
        "longitude",
        "primary_product_needed",
        "accepted_products_json",
        "annual_biomass_capacity_tonnes",
        "current_baseline_fuel",
        "buying_price_per_tonne_inr",
        "coal_replacement_ratio",
        "baseline_coal_cost_per_tonne_inr",
        "carbon_credit_value_per_tonne_inr",
        "description",
        "created_at",
    ),
    "district_utilization_summaries": (
        "id",
        "district_name",
        "year",
        "crop_area_ha",
        "predicted_shell_yield_kg_ha",
        "total_biomass_tonnes",
        "briquettes_tonnes",
        "bioenergy_mwh",
        "biochar_tonnes",
        "co2_offset_tonnes",
        "matched_industry_name",
        "distance_km",
        "producer_profit_inr",
        "factory_savings_inr",
        "updated_at",
    ),
    "shap_feature_attributions": (
        "id",
        "feature_key",
        "feature_name",
        "mean_abs_shap_impact",
        "relative_rank",
        "category",
    ),
    "confirmed_offtake_deals": (
        "id",
        "deal_reference",
        "created_at",
        "origin_district",
        "factory_id",
        "factory_name",
        "factory_category",
        "route_distance_km",
        "wastage_tonnes",
        "product_type",
        "product_quantity_tonnes",
        "buying_price_per_tonne_inr",
        "freight_rate_per_tonne_inr",
        "total_freight_cost_inr",
        "total_processing_cost_inr",
        "gross_sales_revenue_inr",
        "farmer_net_profit_inr",
        "factory_fuel_savings_inr",
        "co2_avoided_tonnes",
        "deal_status",
    ),
}

TABLE_SEARCH_COLUMNS: Dict[str, Tuple[str, ...]] = {
    "districts": ("dist_name", "state_name", "region", "dist_code"),
    "biomass_observations": ("dist_name", "year"),
    "model_benchmarks": ("model_name", "notes"),
    "industrial_off_takers": (
        "id",
        "name",
        "category",
        "sub_category",
        "district",
        "location",
        "primary_product_needed",
        "current_baseline_fuel",
    ),
    "district_utilization_summaries": ("district_name", "year", "matched_industry_name"),
    "shap_feature_attributions": ("feature_key", "feature_name", "category"),
    "confirmed_offtake_deals": (
        "deal_reference",
        "origin_district",
        "factory_id",
        "factory_name",
        "factory_category",
        "product_type",
        "deal_status",
    ),
}

TABLE_DEFAULT_ORDER: Dict[str, str] = {
    "districts": "id ASC",
    "biomass_observations": "id ASC",
    "model_benchmarks": "id ASC",
    "industrial_off_takers": "id ASC",
    "district_utilization_summaries": "id ASC",
    "shap_feature_attributions": "relative_rank ASC, id ASC",
    "confirmed_offtake_deals": "id ASC",
}
