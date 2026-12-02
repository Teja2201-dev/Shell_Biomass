"""
Separated declarative SQLite relational schema definitions.

Preserves all 7 existing tables, column names, types, primary keys,
foreign keys, UNIQUE constraints, DEFAULT values, and B-Tree indexes.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from backend.database.connection import DatabaseManager

SCHEMA_MIGRATIONS_DDL = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

TABLE_DEFINITIONS: Dict[str, str] = {
    "districts": """
    CREATE TABLE IF NOT EXISTS districts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        dist_code INTEGER UNIQUE,
        dist_name TEXT UNIQUE NOT NULL,
        state_name TEXT NOT NULL DEFAULT 'Andhra Pradesh',
        region TEXT NOT NULL,
        latitude REAL NOT NULL,
        longitude REAL NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    "biomass_observations": """
    CREATE TABLE IF NOT EXISTS biomass_observations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        dist_id INTEGER REFERENCES districts(id) ON DELETE CASCADE,
        dist_name TEXT NOT NULL,
        year INTEGER NOT NULL,
        groundnut_area_thousand_ha REAL,
        groundnut_production_thousand_tonnes REAL,
        groundnut_pod_yield_kg_ha REAL,
        estimated_shell_biomass_kg_ha REAL NOT NULL,
        total_shell_biomass_tonnes REAL,
        mean_temperature_c REAL NOT NULL,
        mean_relative_humidity_pct REAL NOT NULL,
        mean_root_zone_soil_wetness REAL NOT NULL,
        annual_precipitation_mm REAL NOT NULL,
        mean_ndvi REAL NOT NULL,
        mean_evi REAL NOT NULL,
        ndvi_std REAL NOT NULL,
        evi_std REAL NOT NULL,
        valid_observations INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(dist_name, year)
    );
    """,
    "model_benchmarks": """
    CREATE TABLE IF NOT EXISTS model_benchmarks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        model_name TEXT UNIQUE NOT NULL,
        mae_kg_ha REAL NOT NULL,
        rmse_kg_ha REAL NOT NULL,
        r2_score REAL NOT NULL,
        mape_pct REAL NOT NULL,
        is_best_model INTEGER DEFAULT 0,
        notes TEXT,
        evaluated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    "industrial_off_takers": """
    CREATE TABLE IF NOT EXISTS industrial_off_takers (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        sub_category TEXT,
        district TEXT NOT NULL,
        location TEXT NOT NULL,
        latitude REAL NOT NULL,
        longitude REAL NOT NULL,
        primary_product_needed TEXT NOT NULL,
        accepted_products_json TEXT NOT NULL,
        annual_biomass_capacity_tonnes REAL NOT NULL,
        current_baseline_fuel TEXT NOT NULL,
        buying_price_per_tonne_inr REAL NOT NULL,
        coal_replacement_ratio REAL NOT NULL,
        baseline_coal_cost_per_tonne_inr REAL NOT NULL,
        carbon_credit_value_per_tonne_inr REAL NOT NULL,
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    "district_utilization_summaries": """
    CREATE TABLE IF NOT EXISTS district_utilization_summaries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        district_name TEXT NOT NULL,
        year INTEGER NOT NULL,
        crop_area_ha REAL NOT NULL,
        predicted_shell_yield_kg_ha REAL NOT NULL,
        total_biomass_tonnes REAL NOT NULL,
        briquettes_tonnes REAL NOT NULL,
        bioenergy_mwh REAL NOT NULL,
        biochar_tonnes REAL NOT NULL,
        co2_offset_tonnes REAL NOT NULL,
        matched_industry_name TEXT,
        distance_km REAL,
        producer_profit_inr REAL,
        factory_savings_inr REAL,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(district_name, year)
    );
    """,
    "shap_feature_attributions": """
    CREATE TABLE IF NOT EXISTS shap_feature_attributions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        feature_key TEXT UNIQUE NOT NULL,
        feature_name TEXT NOT NULL,
        mean_abs_shap_impact REAL NOT NULL,
        relative_rank INTEGER NOT NULL,
        category TEXT
    );
    """,
    "confirmed_offtake_deals": """
    CREATE TABLE IF NOT EXISTS confirmed_offtake_deals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        deal_reference TEXT UNIQUE NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        origin_district TEXT NOT NULL,
        factory_id TEXT NOT NULL REFERENCES industrial_off_takers(id),
        factory_name TEXT NOT NULL,
        factory_category TEXT NOT NULL,
        route_distance_km REAL NOT NULL,
        wastage_tonnes REAL NOT NULL,
        product_type TEXT NOT NULL,
        product_quantity_tonnes REAL NOT NULL,
        buying_price_per_tonne_inr REAL NOT NULL,
        freight_rate_per_tonne_inr REAL NOT NULL,
        total_freight_cost_inr REAL NOT NULL,
        total_processing_cost_inr REAL NOT NULL,
        gross_sales_revenue_inr REAL NOT NULL,
        farmer_net_profit_inr REAL NOT NULL,
        factory_fuel_savings_inr REAL NOT NULL,
        co2_avoided_tonnes REAL NOT NULL,
        deal_status TEXT NOT NULL DEFAULT 'Active'
    );
    """,
}

INDEX_DEFINITIONS: Tuple[Tuple[str, str], ...] = (
    ("idx_obs_dist", "CREATE INDEX IF NOT EXISTS idx_obs_dist ON biomass_observations(dist_name);"),
    ("idx_obs_year", "CREATE INDEX IF NOT EXISTS idx_obs_year ON biomass_observations(year);"),
    ("idx_factory_dist", "CREATE INDEX IF NOT EXISTS idx_factory_dist ON industrial_off_takers(district);"),
    ("idx_factory_cat", "CREATE INDEX IF NOT EXISTS idx_factory_cat ON industrial_off_takers(category);"),
    ("idx_deals_ref", "CREATE INDEX IF NOT EXISTS idx_deals_ref ON confirmed_offtake_deals(deal_reference);"),
)


def apply_base_schema(conn) -> None:
    """Create all domain tables and baseline indexes idempotently using an open connection."""
    cursor = conn.cursor()
    for ddl in TABLE_DEFINITIONS.values():
        cursor.execute(ddl)
    for _, idx_ddl in INDEX_DEFINITIONS:
        cursor.execute(idx_ddl)


def init_database(db_path: Optional[str] = None) -> List[str]:
    """
    Explicitly initialize the SQLite database file and schema.
    Safe to run on existing databases (CREATE IF NOT EXISTS only; preserves all rows).
    """
    manager = DatabaseManager(db_path=db_path, allow_create_file=True)
    with manager.transaction() as conn:
        apply_base_schema(conn)
    return list(TABLE_DEFINITIONS.keys())
