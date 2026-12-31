import json
import logging
from collections.abc import Callable
from importlib.metadata import version
from io import StringIO

import pytest
import structlog
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastapi_canon import Service, inspect_app
from fastapi_canon.composition import server_logging
from fastapi_canon.integrations.database import Database
from fastapi_canon.integrations.logging import Logging

from backend.composition import create_application
from backend.env import EnvSettings
from backend.features.auth.infrastructure import (
    AuthSettings,
    GoogleAuthSettings,
    JwtSettings,
)
from backend.features.llm.infrastructure.settings import LLMCredentials
from backend.features.oauth_connections.infrastructure.settings import (
    SpotifyAuthSettings,
)
from backend.features.spotify.infrastructure import SpotifyProvider
from backend.platform.storage import S3StorageCredentials


def _health_api() -> FastAPI:
    application = create_application(EnvSettings())
    [production_logging] = [
        item for item in application.integrations if isinstance(item, Logging)
    ]
    return application.for_test(
        features=["health"],
        integrations=[Database.for_test(), production_logging],
    ).build(FastAPI())


def _log_output(capsys: pytest.CaptureFixture[str]) -> str:
    captured = capsys.readouterr()
    assert captured.out == ""
    return captured.err


@pytest.mark.parametrize("environment", ["dev", "prod"])
def test_server_keeps_websocket_headers_out_of_debug_logs(
    environment: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ENV", environment)
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")

    config = server_logging(_health_api())
    assert config is not None
    loggers = config["loggers"]
    assert isinstance(loggers, dict)
    assert loggers["uvicorn.error"]["level"] == logging.INFO


@pytest.fixture
def production_api(monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    monkeypatch.setenv("ENV", "prod")
    monkeypatch.setenv("LOG_LEVEL", "INFO")
    return _health_api()


def test_production_logs_identify_the_service_and_protect_callback_urls(
    production_api: FastAPI, capsys: pytest.CaptureFixture[str]
) -> None:
    service = inspect_app(production_api).service
    assert service == Service(
        name="prompster", version=version("backend"), environment="prod"
    )

    with TestClient(production_api):
        structlog.get_logger("agent.deck.store").info(
            "deck.tracks_added",
            requested=5,
            added=3,
            callback="/login?code=private-code&state=private-state",
            prompt="private-prompt",
            exc_info=ValueError("Search /search?query=private-search&q=private-term"),
        )

    output = _log_output(capsys)
    assert "private-" not in output
    records = [json.loads(line) for line in output.splitlines()]
    [record] = [item for item in records if item["logger"] == "agent.deck.store"]
    assert record["event"] == "deck.tracks_added"
    assert record["level"] == "info"
    assert record["schema_version"] == 1
    assert record["service"] == "prompster"
    assert record["service_version"] == service.version
    assert record["environment"] == "prod"
    assert record["service_instance_id"] == service.instance_id
    assert "ValueError" in record["exception"]
    assert record["requested"] == 5
    assert record["added"] == 3
    assert record["prompt"] == "[REDACTED]"


@pytest.mark.parametrize(
    ("variable", "load"),
    [
        ("JWT_SECRET", JwtSettings),
        ("GOOGLE_CLIENT_SECRET", GoogleAuthSettings),
        ("SPOTIFY_CLIENT_SECRET", SpotifyAuthSettings),
        ("SPOTIFY_CLIENT_SECRET", SpotifyProvider().spotify_credentials),
        ("SPOTIFY_TOKEN_ENCRYPTION_KEY", SpotifyAuthSettings),
        ("OPENAI_API_KEY", LLMCredentials),
        ("S3_SECRET_KEY", S3StorageCredentials),
    ],
)
def test_production_logs_mask_loaded_secrets_in_plain_text(
    variable: str,
    load: Callable[[], object],
    production_api: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    request: pytest.FixtureRequest,
) -> None:
    monkeypatch.setenv("S3_ENDPOINT_URL", "http://storage.test")
    monkeypatch.setenv("S3_ACCESS_KEY", "access")
    monkeypatch.setenv("SPOTIFY_CLIENT_ID", "client")
    monkeypatch.setenv("SPOTIFY_CLIENT_SECRET", "client-secret")
    monkeypatch.setenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8000/callback")
    unique = request.node.callspec.indices["variable"]
    monkeypatch.setenv(variable, f"configured/{unique}+1")
    load()

    with TestClient(production_api):
        structlog.get_logger("backend.provider").warning(
            "provider.rejected",
            reason=f"rejected configured/{unique}+1",
            exc_info=RuntimeError(f"body: configured%2F{unique}%2B1"),
        )

    output = _log_output(capsys)
    records = [json.loads(line) for line in output.splitlines()]
    [record] = [item for item in records if item["logger"] == "backend.provider"]
    assert record["reason"] == "rejected [REDACTED]"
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

    output = _log_output(capsys)
    records = [json.loads(line) for line in output.splitlines()]
    [record] = [item for item in records if item["logger"] == "uvicorn.error"]
    assert "RuntimeError" in record["exception"]
    assert "private-" not in output
    assert server_output.getvalue() == ""


def test_login_and_connection_flows_keep_their_state_in_separate_cookies(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SPOTIFY_LOGIN_STATE_COOKIE_NAME", "login")
    connection = SpotifyAuthSettings(
        client_id="client-id",
        client_secret="client-secret",
        redirect_uri="https://example.com/callback",
    )

    assert AuthSettings().spotify_login_state_cookie_name == "login"
    assert connection.state_cookie_name == "spotify_oauth_state"
