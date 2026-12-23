from importlib.metadata import version

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi_canon import Composition, ErrorOptions, Feature, Service
from fastapi_canon.logging import Logging, Redaction
from starlette.middleware import Middleware

from backend.env import EnvSettings, LoggingLevelSettings, LogSecretSettings
from backend.features.auth.feature import feature as auth_feature
from backend.features.health.feature import feature as health_feature
from backend.features.health.presentation import router as health_router
from backend.features.llm.feature import feature as llm_feature
from backend.features.oauth_connections.feature import (
    feature as oauth_connections_feature,
)
from backend.features.session.feature import feature as session_feature
from backend.features.spotify.feature import feature as spotify_feature
from backend.features.user.feature import feature as user_feature
from backend.lifespan import lifespan
from backend.platform.database.di import create_database
from backend.platform.database.settings import DatabaseSettings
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
    providers=(ObjectStorageProvider,),
)


def create_app() -> FastAPI:
    env = EnvSettings()
    app = FastAPI(
        title="Prompster API",
        description="API for Prompster",
        lifespan=lifespan,
        openapi_url=None if env.is_prod else "/openapi.json",
        docs_url=None if env.is_prod else "/docs",
        redoc_url=None if env.is_prod else "/redoc",
    )

    _mount_health_outside_the_versioned_api(app)
    _composition(env).build(app)

    return app


def _mount_health_outside_the_versioned_api(app: FastAPI) -> None:
    app.include_router(health_router)


def _composition(env: EnvSettings) -> Composition:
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
                secrets=LogSecretSettings().maskable,
                query_params=("code", "state", "q", "query"),
            ),
            level=level,
            format="json" if env.is_prod else "console",
            exclusive=env.is_prod,
            overrides={"backend": level, "agent": level, "deck_pdf": level},
        ),
        middleware=(cors,),
    )
