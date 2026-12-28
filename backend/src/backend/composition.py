from importlib.metadata import version

from fastapi.middleware.cors import CORSMiddleware
from fastapi_canon import Composition, ErrorOptions, Feature, Inject, Service, Worker
from fastapi_canon.integrations import Logging, Redaction
from starlette.middleware import Middleware

from backend.env import EnvSettings, LoggingLevelSettings
from backend.features.auth.feature import feature as auth_feature
from backend.features.health.feature import feature as health_feature
from backend.features.llm.feature import feature as llm_feature
from backend.features.oauth_connections.feature import (
    feature as oauth_connections_feature,
)
from backend.features.session.application import RunWorkerOptions
from backend.features.session.feature import (
    feature as session_feature,
    run_worker_jobs,
)
from backend.features.spotify.feature import feature as spotify_feature
from backend.features.user.feature import feature as user_feature
from backend.platform.database.di import create_database
from backend.platform.database.settings import DatabaseSettings
from backend.platform.redis.di import StreamsProvider
from backend.platform.storage.di import ObjectStorageProvider

_FEATURES = (
    auth_feature,
    health_feature,
    llm_feature,
    oauth_connections_feature,
    spotify_feature,
    session_feature,
    user_feature,
)

_PLATFORM_FEATURE = Feature(
    name="platform",
    providers=(ObjectStorageProvider, StreamsProvider),
)


def create_composition(env: EnvSettings) -> Composition:
    level = LoggingLevelSettings().effective_log_level
    cors = Middleware(
        CORSMiddleware,
        allow_origins=env.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
    return Composition(
        features=(_PLATFORM_FEATURE, *_FEATURES),
        database=create_database(DatabaseSettings()),
        errors=ErrorOptions(type_base="https://api.prompster.dev/problems"),
        prefix="/api/v1",
        service=Service(
            name="prompster", version=version("backend"), environment=env.env.value
        ),
        logging=Logging(
            include_extra=("requested", "added", "track_count", "concerns"),
            redaction=Redaction(
                query_params=("code", "state", "q", "query"),
            ),
            level=level,
            format="json" if env.is_prod else "console",
            exclusive=env.is_prod,
            overrides={
                "backend": level,
                "agent": level,
                "deck_pdf": level,
                "uvicorn": "INFO",
            },
        ),
        middleware=(cors,),
        workers=(
            Worker(
                "runner",
                background=run_worker_jobs,
                grace_seconds=_grace_for_running_turns,
            ),
        ),
    )


def _grace_for_running_turns(options: Inject[RunWorkerOptions]) -> float:
    return options.grace_seconds
