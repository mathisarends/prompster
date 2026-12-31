from fastapi_canon import Worker, ref

from backend.composition import FEATURES, create_service, runner_logging
from backend.env import EnvSettings
from backend.features.session.application import RunWorkerOptions
from backend.features.session.presentation import run_jobs
from backend.platform.database.di import create_database
from backend.platform.database.settings import DatabaseSettings

env = EnvSettings()
runner = Worker(
    create_service("runner", env),
    features=FEATURES,
    database=create_database(DatabaseSettings()),
    background=[run_jobs],
    grace_seconds=ref(RunWorkerOptions).grace_seconds,
    logging=runner_logging(env),
)
