"""
Modular Relational Database Package for the Groundnut Shell Biomass System.
"""

from backend.database.config import (
    ALLOWED_TABLES,
    DEFAULT_DB_PATH,
    DOMAIN_TABLES,
    DatabaseConfig,
    DatabaseConnectionError,
    DatabaseError,
    DatabaseValidationError,
    MigrationError,
)
from backend.database.connection import DatabaseManager, get_db_connection
from backend.database.migrations import MigrationRunner, get_migration_status, run_migrations
from backend.database.schema import init_database
from backend.database.services import (
    DatabaseService,
    check_database_integrity,
    get_database_statistics,
    query_table,
    save_deal,
)

__all__ = [
    "ALLOWED_TABLES",
    "DEFAULT_DB_PATH",
    "DOMAIN_TABLES",
    "DatabaseConfig",
    "DatabaseConnectionError",
    "DatabaseError",
    "DatabaseManager",
    "DatabaseService",
    "DatabaseValidationError",
    "MigrationError",
    "MigrationRunner",
    "check_database_integrity",
    "get_database_statistics",
    "get_db_connection",
    "get_migration_status",
    "init_database",
    "query_table",
    "run_migrations",
    "save_deal",
]
