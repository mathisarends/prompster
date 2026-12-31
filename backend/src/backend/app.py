from fastapi import FastAPI

from backend.composition import create_application
from backend.env import EnvSettings
from backend.features.health.presentation import router as health_router


def create_app() -> FastAPI:
    env = EnvSettings()
    app = FastAPI(
        title="Prompster API",
        description="API for Prompster",
        openapi_url=None if env.is_prod else "/openapi.json",
        docs_url=None if env.is_prod else "/docs",
        redoc_url=None if env.is_prod else "/redoc",
    )

    _mount_health_outside_the_versioned_api(app)
    create_application(env).build(app)

    return app


def _mount_health_outside_the_versioned_api(app: FastAPI) -> None:
    app.include_router(health_router)
