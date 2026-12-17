from pydantic_settings import BaseSettings, SettingsConfigDict

_LOCAL_DB_URI_FOR_TESTS_AND_CODEGEN = "postgresql+asyncpg://localhost:5432/prompster"


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    db_uri: str = _LOCAL_DB_URI_FOR_TESTS_AND_CODEGEN
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_pre_ping: bool = True
    db_pool_recycle: int = 1800
