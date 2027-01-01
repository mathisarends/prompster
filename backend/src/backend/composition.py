from importlib.metadata import version

from dishka import Provider, Scope, provide
from fastapi.middleware.cors import CORSMiddleware
from fastapi_canon import Application, ErrorOptions, Feature, Service
from fastapi_canon.integrations.logging import JobLogging, Logging, Redaction
from starlette.middleware import Middleware

from backend.env import EnvSettings, LoggingLevelSettings
from backend.features.auth.feature import feature as auth_feature
from backend.features.health.feature import feature as health_feature
from backend.features.llm.feature import feature as llm_feature
from backend.features.oauth_connections.feature import (
    feature as oauth_connections_feature,
)
from backend.features.session.feature import feature as session_feature
from backend.features.session.presentation import close_abandoned_runs
from backend.features.spotify.feature import feature as spotify_feature
from backend.features.user.feature import feature as user_feature
from backend.platform.database.di import DatabaseSettingsProvider, create_database
from backend.platform.database.settings import DatabaseSettings
from backend.platform.redis.di import StreamsProvider
from backend.platform.storage.di import ObjectStorageProvider

_SLOW_JOB_MS = 5 * 60 * 1000


class EnvironmentProvider(Provider):
    @provide(scope=Scope.APP)
    def environment(self) -> EnvSettings:
        return EnvSettings()

    @provide(scope=Scope.APP)
    def logging_level(self) -> LoggingLevelSettings:
        return LoggingLevelSettings()


FEATURES = (
    Feature(
        name="platform",
        providers=(
            EnvironmentProvider,
            DatabaseSettingsProvider,
            ObjectStorageProvider,
            StreamsProvider,
        ),
    ),
    auth_feature,
    health_feature,
    llm_feature,
    oauth_connections_feature,
    spotify_feature,
    session_feature,
    user_feature,
)


def create_application() -> Application:
    env = EnvSettings()
    cors = Middleware(
        CORSMiddleware,
        allow_origins=env.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
    return Application(
        features=FEATURES,
        errors=ErrorOptions(type_base="https://api.prompster.dev/problems"),
        prefix="/api/v1",
        service=create_service("prompster", env),
        integrations=(create_database(DatabaseSettings()), _create_logging(env)),
        middleware=(cors,),
    )


def runner_logging(env: EnvSettings) -> Logging:
    return _create_logging(
        env,
        jobs=JobLogging(exclude_success=[close_abandoned_runs], slow_ms=_SLOW_JOB_MS),
    )


def create_service(name: str, env: EnvSettings) -> Service:
    return Service(name=name, version=version("backend"), environment=env.env.value)


def _create_logging(env: EnvSettings, *, jobs: JobLogging | None = None) -> Logging:
    return Logging(
        redaction=Redaction(
            keys=("prompt",),
            query_params=("code", "state", "q", "query"),
        ),
        jobs=jobs if jobs is not None else JobLogging(),
        level=LoggingLevelSettings().effective_log_level,
        format="json" if env.is_prod else "console",
        exclusive=env.is_prod,
        overrides={"uvicorn": "INFO"},
    )
