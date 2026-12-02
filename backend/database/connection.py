"""
Centralized database connection and transaction lifecycle management.

Provides explicit SQLite connection handling, guaranteed closing, context-managed
transactions, isolated test database support, and a clean engine adapter boundary
ready for future PostgreSQL support without introducing external dependencies now.
"""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from typing import Iterator, Optional, Protocol

from backend.database.config import (
    DatabaseConfig,
    DatabaseConnectionError,
    DatabaseError,
)


class ConnectionBackend(Protocol):
    """Dialect-neutral connection backend contract for future multi-engine support."""

    param_style: str

    def open_connection(self) -> sqlite3.Connection:
        ...


class SQLiteConnectionBackend:
    """SQLite3 connection backend enforcing foreign keys and Row mapping."""

    param_style = "?"

    def __init__(self, config: DatabaseConfig, ensure_parent_dir: bool = False) -> None:
        self.config = config
        self.ensure_parent_dir = ensure_parent_dir

    def open_connection(self) -> sqlite3.Connection:
        target = self.config.db_path
        if not target:
            raise DatabaseConnectionError("Database path cannot be empty.")

        parent = os.path.dirname(os.path.abspath(target))
        if self.ensure_parent_dir and parent:
            os.makedirs(parent, exist_ok=True)

        try:
            conn = sqlite3.connect(target, timeout=self.config.timeout_seconds)
            if self.config.enable_foreign_keys:
                conn.execute("PRAGMA foreign_keys = ON;")
            conn.row_factory = sqlite3.Row
            return conn
        except sqlite3.Error as exc:
            raise DatabaseConnectionError(
                f"Failed to connect to SQLite database '{target}': {exc}"
            ) from exc


class DatabaseManager:
    """Manages short-lived database connections and atomic transaction contexts."""

    def __init__(
        self,
        db_path: Optional[str] = None,
        engine: Optional[str] = None,
        allow_create_file: bool = False,
    ) -> None:
        self.config = DatabaseConfig.resolve(db_path=db_path, engine=engine)
        self.allow_create_file = allow_create_file
        if self.config.engine != "sqlite":
            raise DatabaseConnectionError(
                f"Database engine '{self.config.engine}' is not enabled in this phase; use 'sqlite'."
            )
        self._backend = SQLiteConnectionBackend(
            self.config, ensure_parent_dir=allow_create_file
        )

    @property
    def db_path(self) -> str:
        return self.config.db_path

    def open(self) -> sqlite3.Connection:
        """Open a configured SQLite connection, validating existence unless creation is enabled."""
        if not self.allow_create_file and not os.path.exists(self.config.db_path):
            raise DatabaseConnectionError(
                f"Database file does not exist at '{self.config.db_path}'. "
                "Initialize or seed the database explicitly before querying."
            )
        return self._backend.open_connection()

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        """Yield a managed connection that is always closed on exit."""
        conn = self.open()
        try:
            yield conn
        finally:
            conn.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Yield a managed connection wrapped in an atomic COMMIT/ROLLBACK transaction."""
        conn = self.open()
        try:
            yield conn
            conn.commit()
        except Exception as exc:
            try:
                conn.rollback()
            except sqlite3.Error:
                pass
            if isinstance(exc, DatabaseError):
                raise
            raise DatabaseError(f"Database transaction rolled back: {exc}") from exc
        finally:
            conn.close()


def get_db_connection(
    db_path: Optional[str] = None,
    allow_create_file: bool = True,
) -> sqlite3.Connection:
    """
    Compatibility helper returning a configured SQLite3 connection with
    foreign keys enabled and sqlite3.Row row factory.
    Caller is responsible for closing the returned connection.
    """
    manager = DatabaseManager(db_path=db_path, allow_create_file=allow_create_file)
    return manager.open()
