from backend.env import AppSettings

_LOCAL_REDIS_URL_FOR_TESTS_AND_CODEGEN = "redis://localhost:6379/0"


class RedisSettings(AppSettings):
    redis_url: str = _LOCAL_REDIS_URL_FOR_TESTS_AND_CODEGEN
