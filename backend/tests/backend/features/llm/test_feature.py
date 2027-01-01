import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastapi_canon.integrations.database import Database

from backend.composition import create_application
from backend.env import EnvSettings

pytestmark = pytest.mark.usefixtures("required_settings")


def _llm_api() -> FastAPI:
    application = create_application(EnvSettings())
    return application.for_test(
        features=["llm"],
        integrations=[Database.for_test()],
    ).build(FastAPI())


def test_the_api_starts_and_offers_openai_models_with_an_api_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "key")

    with TestClient(_llm_api()) as client:
        response = client.get("/api/v1/llm-options")

    providers = {item["provider"] for item in response.json()["items"]}
    assert providers == {"openai", "codex"}


def test_the_api_does_not_start_when_the_default_model_has_no_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "")

    with (
        pytest.raises(ValueError, match="needs provider 'openai'"),
        TestClient(_llm_api()),
    ):
        pass
