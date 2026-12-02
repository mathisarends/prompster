from pathlib import Path

from fastapi_canon.integrations.database import AlembicMigrations, Database

from backend.platform.database.settings import DatabaseSettings

_MIGRATIONS_DIRECTORY = Path(__file__).resolve().parents[4] / "migrations"


def create_database(settings: DatabaseSettings) -> Database:
    return Database(
        url=settings.db_uri,
        engine_options={
            "pool_size": settings.db_pool_size,
            "max_overflow": settings.db_max_overflow,
            "pool_pre_ping": settings.db_pool_pre_ping,
            "pool_recycle": settings.db_pool_recycle,
        },
        migrations=AlembicMigrations(directory=_MIGRATIONS_DIRECTORY),
    )
