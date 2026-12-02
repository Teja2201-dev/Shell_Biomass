"""
High-level database service facade coordinating repositories, integrity
checks, search/pagination queries, and transaction-safe deal persistence.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from backend.database.config import DOMAIN_TABLES
from backend.database.connection import DatabaseManager
from backend.database.repositories import (
    BenchmarkRepository,
    BiomassRepository,
    DealRepository,
    GenericRepository,
    IndustryRepository,
)
from backend.database.schema import INDEX_DEFINITIONS


class DatabaseService:
    """Service layer exposing clean repository-backed database operations."""

    def __init__(self, db_path: Optional[str] = None) -> None:
        self.manager = DatabaseManager(db_path=db_path, allow_create_file=False)
        self.generic = GenericRepository(self.manager)
        self.biomass = BiomassRepository(self.manager)
        self.industries = IndustryRepository(self.manager)
        self.benchmarks = BenchmarkRepository(self.manager)
        self.deals = DealRepository(self.manager)

    def get_statistics(self) -> Dict[str, Any]:
        """Return database file size, SQLite version, and table/column/row stats."""
        sqlite_version, table_stats = self.generic.get_schema_overview()
        target_db = self.manager.db_path
        size_bytes = os.path.getsize(target_db) if os.path.exists(target_db) else 0
        size_kb = round(size_bytes / 1024.0, 1)
        return {
            "db_file": target_db,
            "size_kb": size_kb,
            "size_mb": round(size_kb / 1024.0, 2),
            "sqlite_version": sqlite_version,
            "total_tables": len(DOMAIN_TABLES),
            "table_stats": table_stats,
        }

    def query_table(
        self,
        table_name: str,
        limit: int = 100,
        search: Optional[str] = None,
        offset: int = 0,
        sort_by: Optional[str] = None,
        sort_desc: bool = False,
        strict_table: bool = False,
    ) -> List[Dict[str, Any]]:
        """Query rows from a domain table with parameterized filtering and pagination."""
        return self.generic.query_rows(
            table_name=table_name,
            limit=limit,
            offset=offset,
            search=search,
            sort_by=sort_by,
            sort_desc=sort_desc,
            strict_table=strict_table,
        )

    def count_rows(
        self,
        table_name: str,
        search: Optional[str] = None,
        strict_table: bool = False,
    ) -> int:
        """Return total or search-matched row count for a domain table."""
        return self.generic.count_rows(
            table_name=table_name,
            search=search,
            strict_table=strict_table,
        )

    def save_deal(self, deal_data: Dict[str, Any]) -> str:
        """Persist a confirmed industrial off-take deal and return its reference ID."""
        return self.deals.create_deal(deal_data)

    def check_integrity(self) -> Dict[str, Any]:
        """Run non-destructive SQLite integrity, foreign key, index, and uniqueness checks."""
        with self.manager.connection() as conn:
            cursor = conn.cursor()
            integrity = [r[0] for r in cursor.execute("PRAGMA integrity_check;").fetchall()]
            fk_violations = [
                dict(r) for r in cursor.execute("PRAGMA foreign_key_check;").fetchall()
            ]
            orphan_obs = int(
                cursor.execute(
                    "SELECT COUNT(*) FROM biomass_observations "
                    "WHERE dist_id IS NOT NULL AND dist_id NOT IN (SELECT id FROM districts);"
                ).fetchone()[0]
            )
            orphan_deals = int(
                cursor.execute(
                    "SELECT COUNT(*) FROM confirmed_offtake_deals "
                    "WHERE factory_id NOT IN (SELECT id FROM industrial_off_takers);"
                ).fetchone()[0]
            )
            present_indexes = {
                str(r[0])
                for r in cursor.execute(
                    "SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%';"
                ).fetchall()
            }
            expected_indexes = {name for name, _ in INDEX_DEFINITIONS}
            missing_indexes = sorted(expected_indexes - present_indexes)

            row_counts = {
                table: int(cursor.execute(f"SELECT COUNT(*) FROM {table};").fetchone()[0])
                for table in DOMAIN_TABLES
            }

            return {
                "sqlite_integrity_ok": integrity == ["ok"],
                "integrity_messages": integrity,
                "foreign_key_violations": fk_violations,
                "orphan_observations": orphan_obs,
                "orphan_deals": orphan_deals,
                "present_indexes": sorted(present_indexes),
                "missing_indexes": missing_indexes,
                "row_counts": row_counts,
            }


def get_database_statistics(db_path: Optional[str] = None) -> Dict[str, Any]:
    return DatabaseService(db_path=db_path).get_statistics()


def query_table(
    table_name: str,
    limit: int = 100,
    search: Optional[str] = None,
    db_path: Optional[str] = None,
    offset: int = 0,
    sort_by: Optional[str] = None,
    sort_desc: bool = False,
    strict_table: bool = False,
) -> List[Dict[str, Any]]:
    return DatabaseService(db_path=db_path).query_table(
        table_name=table_name,
        limit=limit,
        search=search,
        offset=offset,
        sort_by=sort_by,
        sort_desc=sort_desc,
        strict_table=strict_table,
    )


def count_table_rows(
    table_name: str,
    search: Optional[str] = None,
    db_path: Optional[str] = None,
    strict_table: bool = False,
) -> int:
    return DatabaseService(db_path=db_path).count_rows(
        table_name=table_name,
        search=search,
        strict_table=strict_table,
    )


def save_deal(deal_data: Dict[str, Any], db_path: Optional[str] = None) -> str:
    return DatabaseService(db_path=db_path).save_deal(deal_data)


def check_database_integrity(db_path: Optional[str] = None) -> Dict[str, Any]:
    return DatabaseService(db_path=db_path).check_integrity()
