"""
Repository for industrial off-takers and bioenergy plant buyers.
"""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, Iterable, List, Optional, Tuple

from backend.database.repositories.generic_repository import BaseRepository


class IndustryRepository(BaseRepository):
    """Read and seed operations on ``industrial_off_takers``."""

    def get_by_id(self, factory_id: str) -> Optional[Dict[str, Any]]:
        with self.manager.connection() as conn:
            row = conn.execute(
                "SELECT * FROM industrial_off_takers WHERE id = ?;",
                (factory_id,),
            ).fetchone()
            return dict(row) if row is not None else None

    def list_by_district(self, district: str) -> List[Dict[str, Any]]:
        with self.manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM industrial_off_takers WHERE district = ? ORDER BY name ASC;",
                (district,),
            ).fetchall()
            return [dict(r) for r in rows]

    def list_all(self) -> List[Dict[str, Any]]:
        with self.manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM industrial_off_takers ORDER BY id ASC;"
            ).fetchall()
            return [dict(r) for r in rows]

    def upsert_factories(
        self, conn: sqlite3.Connection, rows: Iterable[Tuple[Any, ...]]
    ) -> int:
        cursor = conn.cursor()
        cursor.executemany(
            """
            INSERT OR REPLACE INTO industrial_off_takers (
                id, name, category, sub_category, district, location, latitude, longitude,
                primary_product_needed, accepted_products_json, annual_biomass_capacity_tonnes,
                current_baseline_fuel, buying_price_per_tonne_inr, coal_replacement_ratio,
                baseline_coal_cost_per_tonne_inr, carbon_credit_value_per_tonne_inr, description
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            rows,
        )
        return int(
            cursor.execute("SELECT COUNT(*) FROM industrial_off_takers;").fetchone()[0]
        )
