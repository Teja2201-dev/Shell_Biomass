"""
Explicit, idempotent database seeding CLI and library function.

Separated completely from Flask runtime startup so app initialization never
resets, seeds, or overwrites production data.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
from typing import Dict, Optional

from backend.database.config import (
    CSV_COMPARISON,
    CSV_DATASET,
    CSV_SHAP,
    CSV_UTILIZATION,
)
from backend.database.connection import DatabaseManager
from backend.database.repositories import (
    BenchmarkRepository,
    BiomassRepository,
    IndustryRepository,
)
from backend.database.schema import apply_base_schema
from backend.services.industry_matching import DISTRICT_COORDINATES, FACTORY_DATABASE

DIST_CODE_MAP = {
    "Ananthapur": 52,
    "Chittoor": 53,
    "East Godavari": 54,
    "Guntur": 55,
    "Kadapa YSR": 56,
    "Krishna": 57,
    "Kurnool": 58,
    "S.P.S. Nellore": 59,
    "Srikakulam": 60,
    "Visakhapatnam": 61,
    "West Godavari": 62,
}

SAMPLE_DEALS_SQL = """
INSERT OR IGNORE INTO confirmed_offtake_deals (
    deal_reference, origin_district, factory_id, factory_name, factory_category,
    route_distance_km, wastage_tonnes, product_type, product_quantity_tonnes,
    buying_price_per_tonne_inr, freight_rate_per_tonne_inr, total_freight_cost_inr,
    total_processing_cost_inr, gross_sales_revenue_inr, farmer_net_profit_inr,
    factory_fuel_savings_inr, co2_avoided_tonnes, deal_status
) VALUES
('DEAL-AP-2026-001', 'Ananthapur', 'ind-cem-01', 'UltraTech Cement Limited (Tadipatri Works)', 'Cement Manufacturing', 64.0, 100.0, 'Biomass Briquettes', 85.0, 6850.0, 538.0, 45730.0, 157250.0, 582250.0, 379270.0, 139570.0, 181.0, 'Executed'),
('DEAL-AP-2026-002', 'Kadapa YSR', 'ind-cem-02', 'Bharathi Cement Corp (Vicat Group)', 'Cement Manufacturing', 44.8, 120.0, 'Biomass Briquettes', 102.0, 6700.0, 451.6, 46063.2, 188700.0, 683400.0, 448636.8, 134640.0, 209.8, 'Executed'),
('DEAL-AP-2026-003', 'Chittoor', 'ind-foo-03', 'Chittoor Agro & Fruit Processors Association', 'Food & Beverage Processing', 4.4, 50.0, 'Biomass Briquettes', 42.5, 7300.0, 269.8, 11466.5, 78625.0, 310250.0, 220158.5, 89250.0, 93.5, 'Active');
"""


def seed_database(
    db_path: Optional[str] = None,
    include_sample_deals: bool = True,
) -> Dict[str, int]:
    """
    Create schema if missing and idempotently seed all reference tables from CSVs
    and the factory registry without deleting user-confirmed deals.
    """
    manager = DatabaseManager(db_path=db_path, allow_create_file=True)
    biomass_repo = BiomassRepository(manager)
    benchmark_repo = BenchmarkRepository(manager)
    industry_repo = IndustryRepository(manager)
    counts: Dict[str, int] = {}

    with manager.transaction() as conn:
        apply_base_schema(conn)

        district_rows = [
            (
                DIST_CODE_MAP.get(dist_name, 99),
                dist_name,
                coords["region"],
                coords["lat"],
                coords["lon"],
            )
            for dist_name, coords in DISTRICT_COORDINATES.items()
        ]
        counts["districts"] = biomass_repo.upsert_districts(conn, district_rows)

        dist_id_map = {
            str(r["dist_name"]): int(r["id"])
            for r in conn.execute("SELECT id, dist_name FROM districts;").fetchall()
        }

        if os.path.exists(CSV_DATASET):
            obs_rows = []
            with open(CSV_DATASET, "r", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    dname = row["Dist Name"]
                    area = float(row.get("Groundnut Area", 0) or 0)
                    prod = float(row.get("Groundnut Production", 0) or 0)
                    pyield = float(row.get("Groundnut Yield", 0) or 0)
                    shell_yield = float(row.get("estimated_shell_biomass_kg_ha", 0) or 0)
                    tot_biomass = (shell_yield * area * 1000.0) / 1000.0
                    obs_rows.append(
                        (
                            dist_id_map.get(dname),
                            dname,
                            int(row["year"]),
                            area,
                            prod,
                            pyield,
                            shell_yield,
                            tot_biomass,
                            float(row.get("mean_temperature_C", 0)),
                            float(row.get("mean_relative_humidity_pct", 0)),
                            float(row.get("mean_root_zone_soil_wetness", 0)),
                            float(row.get("annual_precipitation_mm", 0)),
                            float(row.get("mean_ndvi", 0)),
                            float(row.get("mean_evi", 0)),
                            float(row.get("ndvi_std", 0)),
                            float(row.get("evi_std", 0)),
                            int(float(row.get("valid_observations", 23))),
                        )
                    )
            counts["biomass_observations"] = biomass_repo.upsert_observations(conn, obs_rows)
        else:
            counts["biomass_observations"] = int(
                conn.execute("SELECT COUNT(*) FROM biomass_observations;").fetchone()[0]
            )

        if os.path.exists(CSV_COMPARISON):
            bench_rows = []
            with open(CSV_COMPARISON, "r", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    mname = row["Model"]
                    bench_rows.append(
                        (
                            mname,
                            float(row["MAE (kg/ha)"]),
                            float(row["RMSE (kg/ha)"]),
                            float(row["R² Score"]),
                            float(row["MAPE (%)"]),
                            1 if "Hybrid" in mname else 0,
                        )
                    )
            counts["model_benchmarks"] = benchmark_repo.upsert_benchmarks(conn, bench_rows)
        else:
            counts["model_benchmarks"] = int(
                conn.execute("SELECT COUNT(*) FROM model_benchmarks;").fetchone()[0]
            )

        factory_rows = [
            (
                fac["id"],
                fac["name"],
                fac["category"],
                fac["sub_category"],
                fac["district"],
                fac["location"],
                fac["lat"],
                fac["lon"],
                fac["primary_product_needed"],
                json.dumps(fac["accepted_products"]),
                fac["annual_biomass_capacity_tonnes"],
                fac["current_baseline_fuel"],
                fac["buying_price_per_tonne_inr"],
                fac["coal_replacement_ratio"],
                fac["baseline_coal_cost_per_tonne_inr"],
                fac["carbon_credit_value_per_tonne_inr"],
                fac["description"],
            )
            for fac in FACTORY_DATABASE
        ]
        counts["industrial_off_takers"] = industry_repo.upsert_factories(conn, factory_rows)

        if os.path.exists(CSV_UTILIZATION):
            util_rows = []
            with open(CSV_UTILIZATION, "r", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    tot_bio = float(row["Total Biomass (Tonnes)"])
                    util_rows.append(
                        (
                            row["District"],
                            int(row["Year"]),
                            float(row["Crop Area (ha)"]),
                            float(row["Predicted Shell Yield (kg/ha)"]),
                            tot_bio,
                            float(row["Briquettes (Tonnes)"]),
                            float(row["Bioenergy (MWh)"]),
                            float(row["Biochar (Tonnes)"]),
                            float(row["CO2 Offset (Tonnes)"]),
                            row.get("Matched Industry", "Regional Industry"),
                            float(row.get("Distance (km)", 45.0) or 45.0),
                            float(row.get("Producer Profit (INR)", tot_bio * 3200.0) or 0.0),
                            float(row.get("Factory Savings (INR)", tot_bio * 1850.0) or 0.0),
                        )
                    )
            counts["district_utilization_summaries"] = (
                biomass_repo.upsert_utilization_summaries(conn, util_rows)
            )
        else:
            counts["district_utilization_summaries"] = int(
                conn.execute("SELECT COUNT(*) FROM district_utilization_summaries;").fetchone()[0]
            )

        if os.path.exists(CSV_SHAP):
            shap_rows = []
            with open(CSV_SHAP, "r", encoding="utf-8") as f:
                for rank, row in enumerate(csv.DictReader(f), 1):
                    fname = row.get("Feature", "")
                    imp = float(row.get("Mean_Abs_SHAP_Impact", 0))
                    cat = (
                        "Climate"
                        if any(w in fname.lower() for w in ["temp", "humid", "precip"])
                        else ("Soil" if "soil" in fname.lower() else "Vegetation")
                    )
                    shap_rows.append(
                        (fname.lower().replace(" ", "_"), fname, imp, rank, cat)
                    )
            counts["shap_feature_attributions"] = biomass_repo.upsert_shap_attributions(
                conn, shap_rows
            )
        else:
            counts["shap_feature_attributions"] = int(
                conn.execute("SELECT COUNT(*) FROM shap_feature_attributions;").fetchone()[0]
            )

        if include_sample_deals:
            conn.execute(SAMPLE_DEALS_SQL)

        counts["confirmed_offtake_deals"] = int(
            conn.execute("SELECT COUNT(*) FROM confirmed_offtake_deals;").fetchone()[0]
        )

    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize and seed SQLite database.")
    parser.add_argument("--db-path", type=str, default=None)
    parser.add_argument(
        "--skip-sample-deals",
        action="store_true",
        help="Do not insert sample demonstration deals.",
    )
    args = parser.parse_args()

    counts = seed_database(
        db_path=args.db_path,
        include_sample_deals=not args.skip_sample_deals,
    )
    print("Database seeding complete:")
    for table_name, row_count in counts.items():
        print(f"  - {table_name}: {row_count} rows")


if __name__ == "__main__":
    main()
