"""
Base repository & generic allowlisted table query/search/pagination operations.
"""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional, Tuple

from backend.database.config import (
    ALLOWED_TABLES,
    DOMAIN_TABLES,
    TABLE_COLUMNS,
    TABLE_DEFAULT_ORDER,
    TABLE_SEARCH_COLUMNS,
    DatabaseValidationError,
)
from backend.database.connection import DatabaseManager


class BaseRepository:
    """Shared base providing a DatabaseManager reference for repositories."""

    def __init__(self, manager: DatabaseManager) -> None:
        self.manager = manager


def validate_table_name(table_name: str, strict: bool = True) -> str:
    """Validate a requested table identifier against the explicit allowlist."""
    if table_name in ALLOWED_TABLES:
        return table_name
    if strict:
        raise DatabaseValidationError(
            f"Invalid or unsupported table '{table_name}'. "
            f"Allowed tables: {sorted(ALLOWED_TABLES)}"
        )
    return "districts"


def validate_column_name(table_name: str, column_name: str) -> str:
    """Validate a column identifier against the schema allowlist for ``table_name``."""
    safe_table = validate_table_name(table_name, strict=True)
    allowed_cols = TABLE_COLUMNS[safe_table]
    if column_name not in allowed_cols:
        raise DatabaseValidationError(
            f"Invalid column '{column_name}' for table '{safe_table}'."
        )
    return column_name


def escape_like_term(term: str) -> str:
    """Escape LIKE wildcard metacharacters while keeping substrings literal."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class GenericRepository(BaseRepository):
    """Allowlisted read, count, search, and pagination queries across domain tables."""

    def _build_search_clause(
        self,
        table_name: str,
        search: Optional[str],
    ) -> Tuple[str, Tuple[Any, ...]]:
        if not search or not search.strip():
            return "", ()
        searchable_cols = TABLE_SEARCH_COLUMNS.get(table_name, ())
        if not searchable_cols:
            return "", ()
        pattern = f"%{escape_like_term(search.strip())}%"
        predicates = [f"CAST({col} AS TEXT) LIKE ? ESCAPE '\\'" for col in searchable_cols]
        return f" WHERE ({' OR '.join(predicates)})", tuple(pattern for _ in searchable_cols)

    def _resolve_order_by(
        self,
        table_name: str,
        sort_by: Optional[str],
        sort_desc: bool,
    ) -> str:
        if sort_by:
            safe_col = validate_column_name(table_name, sort_by)
            direction = "DESC" if sort_desc else "ASC"
            return f"ORDER BY {safe_col} {direction}"
        return f"ORDER BY {TABLE_DEFAULT_ORDER[table_name]}"

    def query_rows(
        self,
        table_name: str,
        limit: int = 100,
        offset: int = 0,
        search: Optional[str] = None,
        sort_by: Optional[str] = None,
        sort_desc: bool = False,
        strict_table: bool = True,
    ) -> List[Dict[str, Any]]:
        """Query rows safely using allowlisted identifiers and parameterized WHERE/LIMIT/OFFSET."""
        safe_table = validate_table_name(table_name, strict=strict_table)
        safe_limit = max(1, min(int(limit), 1000))
        safe_offset = max(0, int(offset))

        where_sql, search_params = self._build_search_clause(safe_table, search)
        order_sql = self._resolve_order_by(safe_table, sort_by, sort_desc)
        sql = f"SELECT * FROM {safe_table}{where_sql} {order_sql} LIMIT ? OFFSET ?;"
        params = (*search_params, safe_limit, safe_offset)

        with self.manager.connection() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [dict(row) for row in rows]

    def count_rows(
        self,
        table_name: str,
        search: Optional[str] = None,
        strict_table: bool = True,
    ) -> int:
        """Count total or search-filtered rows for an allowlisted table."""
        safe_table = validate_table_name(table_name, strict=strict_table)
        where_sql, search_params = self._build_search_clause(safe_table, search)
        sql = f"SELECT COUNT(*) FROM {safe_table}{where_sql};"

        with self.manager.connection() as conn:
            return int(conn.execute(sql, search_params).fetchone()[0])

    def get_schema_overview(self) -> Tuple[str, List[Dict[str, Any]]]:
        """Return SQLite engine version and per-table column/row counts across DOMAIN_TABLES."""
        with self.manager.connection() as conn:
            cursor = conn.cursor()
            table_stats: List[Dict[str, Any]] = []
            for table in DOMAIN_TABLES:
                count = int(cursor.execute(f"SELECT COUNT(*) FROM {table};").fetchone()[0])
                cols = [
                    col[1]
                    for col in cursor.execute(f"PRAGMA table_info({table});").fetchall()
                ]
                table_stats.append(
                    {
                        "table_name": table,
                        "row_count": count,
                        "column_count": len(cols),
                        "columns": cols,
                    }
                )
            sqlite_version = str(cursor.execute("SELECT sqlite_version();").fetchone()[0])
            return sqlite_version, table_stats
