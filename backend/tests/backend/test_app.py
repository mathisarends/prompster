import json
import logging
from importlib.metadata import version
from io import StringIO

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastapi_canon import Service, inspect_app
from fastapi_canon.integrations.database import Database

from backend import app


@pytest.fixture
def production_api(monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    monkeypatch.setenv("ENV", "prod")
    monkeypatch.setenv("LOG_LEVEL", "INFO")
    monkeypatch.setattr(app, "create_database", lambda _: Database(url="sqlite://"))
    return app.create_app()


def test_production_logs_identify_the_service_and_protect_callback_urls(
    production_api: FastAPI, capsys: pytest.CaptureFixture[str]
) -> None:
    service = inspect_app(production_api).service
    assert service == Service(
        name="prompster", version=version("backend"), environment="prod"
    )

    with TestClient(production_api):
        logging.getLogger("agent.deck.store").info(
            "Callback /login?code=private-code&state=private-state",
            exc_info=ValueError("Search /search?query=private-search&q=private-term"),
            extra={"requested": 5, "added": 3, "prompt": "private-prompt"},
        )

    output = capsys.readouterr().out
    assert "private-" not in output
    records = [json.loads(line) for line in output.splitlines()]
    [record] = [item for item in records if item["logger"] == "agent.deck.store"]
    assert record["service"] == "prompster"
    assert record["service_version"] == service.version
    assert record["environment"] == "prod"
    assert record["service_instance_id"] == service.instance_id
    assert "ValueError" in record["exception"]
    assert record["requested"] == 5
    assert record["added"] == 3


@pytest.mark.parametrize(
    "variable",
    [
        "JWT_SECRET",
        "GOOGLE_CLIENT_SECRET",
        "SPOTIFY_CLIENT_SECRET",
        "SPOTIFY_TOKEN_ENCRYPTION_KEY",
        "OPENAI_API_KEY",
        "S3_SECRET_KEY",
    ],
)
def test_production_logs_mask_configured_secrets_in_plain_text(
    variable: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv(variable, "configured/value+1")
    monkeypatch.setenv("ENV", "prod")
    monkeypatch.setattr(app, "create_database", lambda _: Database(url="sqlite://"))

    with TestClient(app.create_app()):
        logging.getLogger("backend.provider").warning(
            "Provider rejected configured/value+1",
            exc_info=RuntimeError("body: configured%2Fvalue%2B1"),
        )

    output = capsys.readouterr().out
    records = [json.loads(line) for line in output.splitlines()]
    [record] = [item for item in records if item["logger"] == "backend.provider"]
    assert record["event"] == "Provider rejected [REDACTED]"
    assert "body: [REDACTED]" in record["exception"]


def test_production_logs_mask_crashes_that_the_server_reports(
    production_api: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    server_output = StringIO()
    server = logging.getLogger("uvicorn")
    monkeypatch.setattr(server, "handlers", [logging.StreamHandler(server_output)])

    with TestClient(production_api):
        logging.getLogger("uvicorn.error").error(
            "Exception in ASGI application",
            exc_info=RuntimeError(
                "GET /callback?code=private-code&state=private-state"
            ),
        )

    output = capsys.readouterr().out
    records = [json.loads(line) for line in output.splitlines()]
    [record] = [item for item in records if item["logger"] == "uvicorn.error"]
    assert "RuntimeError" in record["exception"]
    assert "private-" not in output
    assert server_output.getvalue() == ""
