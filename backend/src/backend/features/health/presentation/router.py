from fastapi_canon import Inject, Router

from backend.features.health.application import ReadinessCheck
from backend.features.health.presentation.errors import (
    SERVICE_NOT_READY_ERROR,
)
from backend.features.health.presentation.schemas import (
    HealthResponse,
    ReadinessResponse,
)

router = Router(
    namespace="system",
    tags=["system"],
)


@router.get("/health")
async def health_check() -> HealthResponse:
    return HealthResponse()


@router.get("/readiness", raises=[SERVICE_NOT_READY_ERROR])
async def readiness_check(
    readiness: Inject[ReadinessCheck],
) -> ReadinessResponse:
    await readiness.check()
    return ReadinessResponse()
