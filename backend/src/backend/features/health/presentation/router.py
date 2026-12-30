from canon import Feature, contract, inject, public
from canon.integrations import http

from backend.features.health.application import ReadinessCheck
from backend.features.health.presentation.errors import (
    SERVICE_NOT_READY_ERROR,
)
from backend.features.health.presentation.schema import (
    HealthResponse,
    ReadinessResponse,
)


class System(Feature, requires=public):
    @http.get("/health")
    async def health_check(self) -> HealthResponse:
        return HealthResponse()

    @http.get("/readiness")
    @contract(raises=[SERVICE_NOT_READY_ERROR])
    async def readiness_check(
        self, readiness: ReadinessCheck = inject()
    ) -> ReadinessResponse:
        await readiness()
        return ReadinessResponse()
