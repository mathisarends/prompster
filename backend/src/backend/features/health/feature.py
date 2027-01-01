from fastapi_canon import Feature

from backend.features.health.infrastructure import HealthProvider
from backend.features.health.presentation import errors

feature = Feature(
    name="health",
    providers=[HealthProvider],
    raises=[errors.SERVICE_NOT_READY],
)
