from pydantic import Field, SecretStr

from backend.env import AppSettings

_LOCAL_DB_URI_FOR_TESTS_AND_CODEGEN = SecretStr(
    "postgresql+asyncpg://localhost:5432/prompster"
)


class DatabaseSettings(AppSettings):
    db_uri: SecretStr = Field(
        default=_LOCAL_DB_URI_FOR_TESTS_AND_CODEGEN,
        description=(
            "SQLAlchemy URL with the asyncpg driver. "
            "Default: database prompster on localhost."
        ),
    )
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_pre_ping: bool = True
    db_pool_recycle: int = Field(
        default=1800, description="Seconds after which a connection is replaced."
    )
