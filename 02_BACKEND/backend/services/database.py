"""
Compatibility facade for legacy ``backend.services.database`` imports.

All relational database connection management, schemas, migrations, seeding,
repositories, and integrity services reside in ``backend.database``.
"""

from __future__ import annotations

import os

from backend.database.config import DEFAULT_DB_PATH
from backend.database.connection import get_db_connection
from backend.database.schema import init_database
from backend.database.seed import seed_database
from backend.database.services import (
    DatabaseService,
    check_database_integrity,
    count_table_rows,
    get_database_statistics,
    query_table,
    save_deal,
)

DB_DIR = os.path.dirname(DEFAULT_DB_PATH)
DB_FILE = DEFAULT_DB_PATH

__all__ = [
    "DB_DIR",
    "DB_FILE",
    "DatabaseService",
    "check_database_integrity",
    "count_table_rows",
    "get_database_statistics",
    "get_db_connection",
    "init_database",
    "query_table",
    "save_deal",
    "seed_database",
]


if __name__ == "__main__":
    counts = seed_database()
    stats = get_database_statistics()
    print(f"SQLite {stats['sqlite_version']} | {stats['db_file']} ({stats['size_kb']} KB)")
    for t in stats["table_stats"]:
        print(f"  - {t['table_name']}: {t['row_count']} records ({t['column_count']} cols)")
