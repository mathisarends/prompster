from fastapi_canon import Worker, ref

from backend.composition import FEATURES, create_service, runner_logging
from backend.env import EnvSettings
from backend.features.session.application import RunWorkerOptions
from backend.features.session.presentation import background
from backend.platform.database.di import create_database
from backend.platform.database.settings import DatabaseSettings


def create_runner() -> Worker:
    env = EnvSettings()
    return Worker(
        create_service("runner", env),
        features=FEATURES,
        background=[background],
        grace_seconds=ref(RunWorkerOptions).grace_seconds,
        integrations=(create_database(DatabaseSettings()), runner_logging(env)),
    )
