from backend.env import AppSettings

_LOCAL_DB_URI_FOR_TESTS_AND_CODEGEN = "postgresql+asyncpg://localhost:5432/prompster"


class DatabaseSettings(AppSettings):
    db_uri: str = _LOCAL_DB_URI_FOR_TESTS_AND_CODEGEN
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_pre_ping: bool = True
    db_pool_recycle: int = 1800
