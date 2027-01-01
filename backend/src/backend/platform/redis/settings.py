from pydantic import Field, SecretStr

from backend.env import AppSettings

_LOCAL_REDIS_URL_FOR_TESTS_AND_CODEGEN = SecretStr("redis://localhost:6379/0")


class RedisSettings(AppSettings):
    redis_url: SecretStr = Field(
        default=_LOCAL_REDIS_URL_FOR_TESTS_AND_CODEGEN,
        description="Redis URL. Default: port 6379 on localhost.",
    )
