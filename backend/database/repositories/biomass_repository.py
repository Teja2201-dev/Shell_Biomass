"""
Biomass domain repository covering districts, historical observations,
utilization summaries, and global TreeSHAP attributions.
"""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, Iterable, List, Optional, Tuple

from backend.database.repositories.generic_repository import BaseRepository


class BiomassRepository(BaseRepository):
    """Data access operations for districts, observations, utilization, and SHAP tables."""

    def list_districts(self) -> List[Dict[str, Any]]:
        with self.manager.connection() as conn:
            rows = conn.execute("SELECT * FROM districts ORDER BY dist_name ASC;").fetchall()
            return [dict(r) for r in rows]

    def get_district_id_map(self) -> Dict[str, int]:
        with self.manager.connection() as conn:
            rows = conn.execute("SELECT id, dist_name FROM districts;").fetchall()
            return {str(r["dist_name"]): int(r["id"]) for r in rows}

    def list_observations(
        self,
        district: Optional[str] = None,
        year: Optional[int] = None,
        limit: int = 200,
    ) -> List[Dict[str, Any]]:
        clauses = []
        params: List[Any] = []
        if district:
            clauses.append("dist_name = ?")
            params.append(district)
        if year is not None:
            clauses.append("year = ?")
            params.append(int(year))
        where_sql = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = (
            f"SELECT * FROM biomass_observations{where_sql} "
            "ORDER BY dist_name ASC, year DESC LIMIT ?;"
        )
        params.append(max(1, min(int(limit), 1000)))
        with self.manager.connection() as conn:
            return [dict(r) for r in conn.execute(sql, tuple(params)).fetchall()]

    def upsert_districts(
        self, conn: sqlite3.Connection, rows: Iterable[Tuple[Any, ...]]
    ) -> int:
        cursor = conn.cursor()
        cursor.executemany(
            """
            INSERT OR REPLACE INTO districts
            (dist_code, dist_name, state_name, region, latitude, longitude)
            VALUES (?, ?, 'Andhra Pradesh', ?, ?, ?);
            """,
            rows,
        )
        return int(cursor.execute("SELECT COUNT(*) FROM districts;").fetchone()[0])

    def upsert_observations(
        self, conn: sqlite3.Connection, rows: Iterable[Tuple[Any, ...]]
    ) -> int:
        cursor = conn.cursor()
        cursor.executemany(
            """
            INSERT OR REPLACE INTO biomass_observations (
                dist_id, dist_name, year, groundnut_area_thousand_ha,
                groundnut_production_thousand_tonnes, groundnut_pod_yield_kg_ha,
                estimated_shell_biomass_kg_ha, total_shell_biomass_tonnes,
                mean_temperature_c, mean_relative_humidity_pct,
                mean_root_zone_soil_wetness, annual_precipitation_mm,
                mean_ndvi, mean_evi, ndvi_std, evi_std, valid_observations
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            rows,
        )
        return int(
            cursor.execute("SELECT COUNT(*) FROM biomass_observations;").fetchone()[0]
        )

    def upsert_utilization_summaries(
        self, conn: sqlite3.Connection, rows: Iterable[Tuple[Any, ...]]
    ) -> int:
        cursor = conn.cursor()
        cursor.executemany(
            """
            INSERT OR REPLACE INTO district_utilization_summaries (
                district_name, year, crop_area_ha, predicted_shell_yield_kg_ha,
                total_biomass_tonnes, briquettes_tonnes, bioenergy_mwh, biochar_tonnes,
                co2_offset_tonnes, matched_industry_name, distance_km, producer_profit_inr,
                factory_savings_inr
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            rows,
        )
        return int(
            cursor.execute("SELECT COUNT(*) FROM district_utilization_summaries;").fetchone()[0]
        )

    def upsert_shap_attributions(
        self, conn: sqlite3.Connection, rows: Iterable[Tuple[Any, ...]]
    ) -> int:
        cursor = conn.cursor()
        cursor.executemany(
            """
            INSERT OR REPLACE INTO shap_feature_attributions (
                feature_key, feature_name, mean_abs_shap_impact, relative_rank, category
            ) VALUES (?, ?, ?, ?, ?);
            """,
            rows,
        )
        return int(
            cursor.execute("SELECT COUNT(*) FROM shap_feature_attributions;").fetchone()[0]
        )
