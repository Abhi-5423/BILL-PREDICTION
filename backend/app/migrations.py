"""Small additive schema migration registry for the local SQLite application.

The gas module adds new tables only. Existing electricity tables are never
rewritten, so older databases can be upgraded safely at API startup.
"""
from sqlalchemy import text
from sqlalchemy.engine import Engine
from .database import Base


def migrate_database(engine: Engine) -> None:
    Base.metadata.create_all(bind=engine)
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE IF NOT EXISTS schema_migrations "
            "(migration_id VARCHAR(100) PRIMARY KEY, applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP)"
        ))
        connection.execute(
            text("INSERT OR IGNORE INTO schema_migrations (migration_id) VALUES (:migration_id)"),
            {"migration_id": "0001_add_png_lpg_gas_tables"},
        )
