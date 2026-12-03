"""
Repository for confirmed industrial biomass off-take deals (`confirmed_offtake_deals`).
"""

from __future__ import annotations

from datetime import datetime
import sqlite3
from typing import Any, Dict, List, Optional

from backend.database.config import DatabaseValidationError
from backend.database.repositories.generic_repository import BaseRepository

VALID_DEAL_STATUSES = frozenset({"Active", "Confirmed", "Executed", "Cancelled"})


class DealRepository(BaseRepository):
    """Transaction-safe persistence & retrieval for ``confirmed_offtake_deals``."""

    def _generate_unique_reference(self, conn: sqlite3.Connection) -> str:
        base_ref = f"DEAL-AP-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        candidate = base_ref
        suffix = 1
        while (
            conn.execute(
                "SELECT 1 FROM confirmed_offtake_deals WHERE deal_reference = ?;",
                (candidate,),
            ).fetchone()
            is not None
        ):
            candidate = f"{base_ref}-{suffix:02d}"
            suffix += 1
        return candidate

    def create_deal(self, deal_data: Dict[str, Any]) -> str:
        """Persist a confirmed deal inside a single transaction and return its deal_reference."""
        factory_id = str(deal_data["factory_id"])
        with self.manager.transaction() as conn:
            factory_exists = conn.execute(
                "SELECT 1 FROM industrial_off_takers WHERE id = ?;",
                (factory_id,),
            ).fetchone()
            if factory_exists is None:
                raise DatabaseValidationError(
                    f"Referenced industrial_off_takers id '{factory_id}' does not exist."
                )

            ref = self._generate_unique_reference(conn)
            distance_km = float(deal_data["distance_km"])
            freight_rate = float(
                deal_data.get("freight_rate_per_tonne", 250.0 + 4.5 * distance_km)
            )
            conn.execute(
                """
                INSERT INTO confirmed_offtake_deals (
                    deal_reference, origin_district, factory_id, factory_name, factory_category,
                    route_distance_km, wastage_tonnes, product_type, product_quantity_tonnes,
                    buying_price_per_tonne_inr, freight_rate_per_tonne_inr, total_freight_cost_inr,
                    total_processing_cost_inr, gross_sales_revenue_inr, farmer_net_profit_inr,
                    factory_fuel_savings_inr, co2_avoided_tonnes, deal_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    ref,
                    deal_data["origin_district"],
                    factory_id,
                    deal_data["name"],
                    deal_data["category"],
                    distance_km,
                    float(deal_data["raw_wastage_tonnes"]),
                    deal_data["product_offered"],
                    float(deal_data["product_quantity_tonnes"]),
                    float(deal_data["buying_price_per_tonne_inr"]),
                    freight_rate,
                    float(deal_data["transport_cost_inr"]),
                    float(deal_data["processing_cost_inr"]),
                    float(deal_data["gross_revenue_inr"]),
                    float(deal_data["producer_net_profit_inr"]),
                    float(deal_data["factory_total_benefit_inr"]),
                    float(deal_data["co2_avoided_tonnes"]),
                    "Confirmed",
                ),
            )
        return ref

    def get_by_reference(self, deal_reference: str) -> Optional[Dict[str, Any]]:
        with self.manager.connection() as conn:
            row = conn.execute(
                "SELECT * FROM confirmed_offtake_deals WHERE deal_reference = ?;",
                (deal_reference,),
            ).fetchone()
            return dict(row) if row is not None else None

    def list_deals(self, limit: int = 100) -> List[Dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 1000))
        with self.manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM confirmed_offtake_deals ORDER BY id ASC LIMIT ?;",
                (safe_limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def update_status(self, deal_reference: str, status: str) -> bool:
        if status not in VALID_DEAL_STATUSES:
            raise DatabaseValidationError(f"Unsupported deal status '{status}'.")
        with self.manager.transaction() as conn:
            cursor = conn.execute(
                "UPDATE confirmed_offtake_deals SET deal_status = ? WHERE deal_reference = ?;",
                (status, deal_reference),
            )
            return cursor.rowcount > 0
