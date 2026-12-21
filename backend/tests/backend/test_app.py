import json
import logging
from importlib.metadata import version

import pytest
from fastapi.testclient import TestClient
from fastapi_canon import Service, inspect_app
from fastapi_canon.integrations.database import Database

from backend import app


def test_production_logs_identify_the_service_and_protect_callback_urls(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("ENV", "prod")
    monkeypatch.setenv("LOG_LEVEL", "INFO")
    monkeypatch.setattr(app, "create_database", lambda _: Database(url="sqlite://"))
    api = app.create_app()
    service = inspect_app(api).service
    assert service == Service(
        name="prompster", version=version("backend"), environment="prod"
    )

    with TestClient(api):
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
