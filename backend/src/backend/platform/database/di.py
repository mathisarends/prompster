from dishka import Provider, Scope, provide
from fastapi_canon.integrations.database import Database

from backend.platform.database.settings import DatabaseSettings


class DatabaseSettingsProvider(Provider):
    @provide(scope=Scope.APP)
    def settings(self) -> DatabaseSettings:
        return DatabaseSettings()


def create_database(settings: DatabaseSettings) -> Database:
    return Database(
        url=settings.db_uri.get_secret_value(),
        engine_options={
            "pool_size": settings.db_pool_size,
            "max_overflow": settings.db_max_overflow,
            "pool_pre_ping": settings.db_pool_pre_ping,
            "pool_recycle": settings.db_pool_recycle,
        },
    )
