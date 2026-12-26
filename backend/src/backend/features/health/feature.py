from fastapi_canon import Feature

from backend.features.health.infrastructure import HealthProvider
from backend.features.health.presentation import SERVICE_NOT_READY_ERROR

feature = Feature(
    name="health",
    providers=[HealthProvider],
    raises=[SERVICE_NOT_READY_ERROR],
)
