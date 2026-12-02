"""
Repository for stored ML model benchmark metrics (`model_benchmarks`).
"""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, Iterable, List, Optional, Tuple

from backend.database.repositories.generic_repository import BaseRepository


class BenchmarkRepository(BaseRepository):
    """CRUD & lookup operations for ``model_benchmarks``."""

    def list_all(self) -> List[Dict[str, Any]]:
        with self.manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM model_benchmarks ORDER BY mae_kg_ha ASC, id ASC;"
            ).fetchall()
            return [dict(r) for r in rows]

    def get_by_name(self, model_name: str) -> Optional[Dict[str, Any]]:
        with self.manager.connection() as conn:
            row = conn.execute(
                "SELECT * FROM model_benchmarks WHERE model_name = ?;",
                (model_name,),
            ).fetchone()
            return dict(row) if row is not None else None

    def get_best_model(self) -> Optional[Dict[str, Any]]:
        with self.manager.connection() as conn:
            row = conn.execute(
                "SELECT * FROM model_benchmarks ORDER BY is_best_model DESC, mae_kg_ha ASC LIMIT 1;"
            ).fetchone()
            return dict(row) if row is not None else None

    def upsert_benchmarks(
        self, conn: sqlite3.Connection, rows: Iterable[Tuple[Any, ...]]
    ) -> int:
        cursor = conn.cursor()
        cursor.executemany(
            """
            INSERT OR REPLACE INTO model_benchmarks (
                model_name, mae_kg_ha, rmse_kg_ha, r2_score, mape_pct, is_best_model
            ) VALUES (?, ?, ?, ?, ?, ?);
            """,
            rows,
        )
        return int(cursor.execute("SELECT COUNT(*) FROM model_benchmarks;").fetchone()[0])
