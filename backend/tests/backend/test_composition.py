import asyncio
import json
import logging
from importlib.metadata import version
from io import StringIO

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.composition import create_api, create_runner

pytestmark = pytest.mark.usefixtures("runtime_env")


def _log_output(capsys: pytest.CaptureFixture[str]) -> str:
    captured = capsys.readouterr()
    assert captured.out == ""
    return captured.err


@pytest.fixture
def production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENV", "prod")
    monkeypatch.setenv("LOG_LEVEL", "INFO")


def test_only_the_runner_has_background_jobs() -> None:
    api = create_api()
    runner = create_runner()
    assert api.plan.methods
    assert not api.plan.workers
    assert len(runner.plan.workers) == 3
    assert not runner.plan.methods
    assert api.info.version == runner.info.version == version("backend")


@pytest.mark.parametrize("environment", ["dev", "prod"])
def test_server_keeps_websocket_headers_out_of_debug_logs(
    environment: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ENV", environment)
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    errors = logging.getLogger("uvicorn.error")
    previous = errors.level
    with TestClient(create_app(create_api())) as client:
        assert errors.level == logging.INFO
        assert logging.getLogger("uvicorn.access").disabled
        for path in ("/docs", "/openapi.json", "/redoc", "/docs/oauth2-redirect"):
            assert client.get(path).status_code == (
                200 if environment == "dev" else 404
            )
    assert errors.level == previous


@pytest.mark.usefixtures("production")
def test_production_logs_identify_the_service_and_protect_callback_urls(
    capsys: pytest.CaptureFixture[str],
) -> None:
    async def run() -> None:
        async with create_api().open():
            logging.getLogger("agent.deck.store").info(
                "Callback /login?code=private-code&state=private-state "
                "redis://:private-password@cache.test/0",
                exc_info=ValueError(
                    "Search /search?query=private-search&q=private-term"
                ),
                extra={"requested": 5, "added": 3, "prompt": "private-prompt"},
            )

    asyncio.run(run())
    output = _log_output(capsys)
    assert "private-" not in output
    records = [json.loads(line) for line in output.splitlines()]
    [record] = [item for item in records if item["logger"] == "agent.deck.store"]
    assert record["schema_version"] == 1
    assert record["service"] == "prompster"
    assert record["service_version"] == version("backend")
    assert record["environment"] == "prod"
    assert record["service_instance_id"]
    assert "ValueError" in record["exception"]
    assert record["requested"] == 5
    assert record["added"] == 3


@pytest.mark.usefixtures("production")
@pytest.mark.parametrize(
    ("variable", "process"),
    [
        ("JWT_SECRET", "api"),
        ("GOOGLE_CLIENT_SECRET", "api"),
        ("SPOTIFY_CLIENT_SECRET", "api"),
        ("SPOTIFY_CLIENT_SECRET", "runner"),
        ("SPOTIFY_TOKEN_ENCRYPTION_KEY", "api"),
        ("OPENAI_API_KEY", "runner"),
        ("S3_SECRET_KEY", "api"),
    ],
)
def test_production_logs_mask_loaded_secrets_in_plain_text(
    variable: str,
    process: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv(variable, "configured/key+1")

    async def run() -> None:
        application = create_api() if process == "api" else create_runner()
        async with application.open():
            logging.getLogger("backend.provider").warning(
                "Provider rejected configured/%s+1",
                "key",
                exc_info=RuntimeError("body: configured%2Fkey%2B1"),
            )

    asyncio.run(run())
    output = _log_output(capsys)
    records = [json.loads(line) for line in output.splitlines()]
    [record] = [item for item in records if item["logger"] == "backend.provider"]
    assert record["event"] == "Provider rejected [REDACTED]"
    assert "body: [REDACTED]" in record["exception"]


@pytest.mark.usefixtures("production")
def test_production_logs_mask_crashes_that_the_server_reports(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    server_output = StringIO()
    server = logging.getLogger("uvicorn")
    monkeypatch.setattr(server, "handlers", [logging.StreamHandler(server_output)])

    with TestClient(create_app(create_api())):
        logging.getLogger("uvicorn.error").error(
            "Exception in ASGI application",
            exc_info=RuntimeError(
                "GET /callback?code=private-code&state=private-state"
            ),
        )

    output = _log_output(capsys)
    records = [json.loads(line) for line in output.splitlines()]
    [record] = [item for item in records if item["logger"] == "uvicorn.error"]
    assert "RuntimeError" in record["exception"]
    assert "private-" not in output
    assert server_output.getvalue() == ""
