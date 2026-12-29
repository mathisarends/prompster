from canon import Application
from canon.integrations.fastapi import create_app
from canon.testing import instance
from fastapi.testclient import TestClient

from backend.features.health.application import ReadinessCheck
from backend.features.health.domain import ServiceNotReadyError
from backend.features.health.presentation import System


class _ReadinessCheckStub(ReadinessCheck):
    def __init__(self, ready: bool) -> None:
        self._ready = ready

    async def __call__(self) -> None:
        if not self._ready:
            raise ServiceNotReadyError


def _client(*, ready: bool = True) -> TestClient:
    app = Application(System, instance(ReadinessCheck, _ReadinessCheckStub(ready)))
    return TestClient(create_app(app))


class TestHealthRouter:
    def test_health_check_returns_ok(self) -> None:
        with _client() as client:
            response = client.get("/health")

        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    def test_readiness_check_returns_ready(self) -> None:
        with _client(ready=True) as client:
            response = client.get("/readiness")

        assert response.status_code == 200
        assert response.json() == {"status": "ready"}

    def test_readiness_check_returns_service_unavailable_when_not_ready(self) -> None:
        with _client(ready=False) as client:
            response = client.get("/readiness")

        assert response.status_code == 503
        assert response.json()["code"] == "service_not_ready"
