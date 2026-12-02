"""Application-facing database service exports."""

from backend.database.services.database_service import (
    DatabaseService,
    check_database_integrity,
    count_table_rows,
    get_database_statistics,
    query_table,
    save_deal,
)

__all__ = [
    "DatabaseService",
    "check_database_integrity",
    "count_table_rows",
    "get_database_statistics",
    "query_table",
    "save_deal",
]
