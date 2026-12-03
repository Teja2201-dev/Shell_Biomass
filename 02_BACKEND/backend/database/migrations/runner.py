"""
Lightweight, ordered, transaction-safe schema migration runner.

Tracks applied versions in ``schema_migrations`` without external dependencies
or destructive table rebuilds. Safe for both fresh databases and existing populated
databases.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import sqlite3
from typing import Callable, List, Optional, Tuple

from backend.database.config import MigrationError
from backend.database.connection import DatabaseManager
from backend.database.schema import SCHEMA_MIGRATIONS_DDL, apply_base_schema


@dataclass(frozen=True)
class Migration:
    """Single versioned migration step."""

    version: str
    name: str
    description: str
    upgrade: Callable[[sqlite3.Connection], None]


@dataclass(frozen=True)
class MigrationStatusReport:
    """Summary of migration state after inspection or upgrade."""

    db_path: str
    current_version: Optional[str]
    applied_versions: Tuple[str, ...]
    pending_versions: Tuple[str, ...]
    newly_applied: Tuple[str, ...]


def _migration_001_initial_schema(conn: sqlite3.Connection) -> None:
    apply_base_schema(conn)


def _migration_002_secondary_lookup_indexes(conn: sqlite3.Connection) -> None:
    cursor = conn.cursor()
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_util_dist_year "
        "ON district_utilization_summaries(district_name, year);"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_deals_factory_status "
        "ON confirmed_offtake_deals(factory_id, deal_status);"
    )


MIGRATIONS: Tuple[Migration, ...] = (
    Migration(
        version="001",
        name="initial_schema",
        description="Create canonical 7-table relational schema and primary B-Tree indexes.",
        upgrade=_migration_001_initial_schema,
    ),
    Migration(
        version="002",
        name="secondary_lookup_indexes",
        description="Add non-destructive lookup indexes for utilization summaries and deal status.",
        upgrade=_migration_002_secondary_lookup_indexes,
    ),
)


class MigrationRunner:
    """Applies and audits ordered SQLite schema migrations."""

    def __init__(
        self,
        db_path: Optional[str] = None,
        migrations: Tuple[Migration, ...] = MIGRATIONS,
    ) -> None:
        self.db_path = db_path
        self.migrations = tuple(sorted(migrations, key=lambda m: m.version))

    def _ensure_migrations_table(self, conn: sqlite3.Connection) -> None:
        conn.execute(SCHEMA_MIGRATIONS_DDL)

    def _fetch_applied_versions(self, conn: sqlite3.Connection) -> List[str]:
        rows = conn.execute(
            "SELECT version FROM schema_migrations ORDER BY version ASC;"
        ).fetchall()
        return [str(r[0]) for r in rows]

    def get_status(self) -> MigrationStatusReport:
        manager = DatabaseManager(db_path=self.db_path, allow_create_file=False)
        with manager.connection() as conn:
            has_table = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_migrations';"
            ).fetchone()
            applied = self._fetch_applied_versions(conn) if has_table else []

        pending = [m.version for m in self.migrations if m.version not in applied]
        return MigrationStatusReport(
            db_path=manager.db_path,
            current_version=applied[-1] if applied else None,
            applied_versions=tuple(applied),
            pending_versions=tuple(pending),
            newly_applied=(),
        )

    def apply_all(self, target_version: Optional[str] = None) -> MigrationStatusReport:
        """Apply all unapplied migrations up to ``target_version`` inside per-migration transactions."""
        manager = DatabaseManager(db_path=self.db_path, allow_create_file=True)
        with manager.transaction() as conn:
            self._ensure_migrations_table(conn)
            applied_set = set(self._fetch_applied_versions(conn))

        newly_applied: List[str] = []
        for migration in self.migrations:
            if target_version is not None and migration.version > target_version:
                break
            if migration.version in applied_set:
                continue
            try:
                with manager.transaction() as conn:
                    migration.upgrade(conn)
                    conn.execute(
                        "INSERT INTO schema_migrations (version, name) VALUES (?, ?);",
                        (migration.version, migration.name),
                    )
                applied_set.add(migration.version)
                newly_applied.append(migration.version)
            except Exception as exc:
                raise MigrationError(
                    f"Migration {migration.version}_{migration.name} failed: {exc}"
                ) from exc

        final_applied = sorted(applied_set)
        pending = [m.version for m in self.migrations if m.version not in applied_set]
        return MigrationStatusReport(
            db_path=manager.db_path,
            current_version=final_applied[-1] if final_applied else None,
            applied_versions=tuple(final_applied),
            pending_versions=tuple(pending),
            newly_applied=tuple(newly_applied),
        )


def run_migrations(
    db_path: Optional[str] = None,
    target_version: Optional[str] = None,
) -> MigrationStatusReport:
    return MigrationRunner(db_path=db_path).apply_all(target_version=target_version)


def get_migration_status(db_path: Optional[str] = None) -> MigrationStatusReport:
    return MigrationRunner(db_path=db_path).get_status()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run or inspect SQLite schema migrations.")
    parser.add_argument("--db-path", type=str, default=None)
    parser.add_argument("--status", action="store_true", help="Inspect without modifying DB.")
    parser.add_argument("--target", type=str, default=None, help="Target migration version.")
    args = parser.parse_args()

    runner = MigrationRunner(db_path=args.db_path)
    report = runner.get_status() if args.status else runner.apply_all(target_version=args.target)
    print(
        f"DB={report.db_path} | current={report.current_version} | "
        f"applied={list(report.applied_versions)} | pending={list(report.pending_versions)} | "
        f"newly_applied={list(report.newly_applied)}"
    )


if __name__ == "__main__":
    main()
