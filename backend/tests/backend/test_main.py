import json
from uuid import UUID

import pytest
from canon.contracts import export, project
from canon.integrations.fastapi import create_app as asgi_app
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.composition import create_api
from backend.env import EnvSettings
from backend.features.auth.infrastructure import JwtSettings
from backend.features.auth.infrastructure.jwt import JwtTokenIssuer
from backend.main import api, app

pytestmark = pytest.mark.usefixtures("runtime_env")


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/v1/users/me"),
        ("GET", "/api/v1/sessions"),
        ("POST", "/api/v1/sessions/00000000-0000-0000-0000-000000000001/star"),
        ("GET", "/api/v1/sessions/00000000-0000-0000-0000-000000000001/playlist/pdf"),
        ("GET", "/api/v1/sessions/entries/kind/schema"),
        ("GET", "/api/v1/spotify/search"),
        ("GET", "/api/v1/auth/spotify/token"),
        ("POST", "/api/v1/image-attachments"),
    ],
)
def test_protected_routes_require_an_access_cookie(method: str, path: str) -> None:
    with TestClient(app) as client:
        response = client.request(method, path)

    assert response.status_code == 401
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["code"] == "authentication_required"


def test_only_probes_sign_in_and_model_options_are_public() -> None:
    public = {
        method.name
        for method in api.plan.methods
        if method.access is None and method.handshake is None
    }

    assert public == {
        "auth.google_callback",
        "auth.google_login",
        "auth.logout",
        "auth.spotify_login",
        "auth.spotify_login_callback",
        "llm.list_options",
        "system.health_check",
        "system.readiness_check",
    }


def test_access_logs_correlate_problems_without_logging_credentials(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("ENV", "prod")
    monkeypatch.setenv("LOG_LEVEL", "INFO")
    with TestClient(create_app(create_api())) as client:
        response = client.get(
            "/api/v1/sessions?q=private-search",
            headers={
                "origin": EnvSettings().frontend_base_url,
                "cookie": "access_token=invalid-credential",
            },
        )

    assert response.status_code == 401
    assert "X-Request-ID" in response.headers["access-control-expose-headers"]
    output = capsys.readouterr().err
    records = [json.loads(line) for line in output.splitlines()]
    [access] = [
        record for record in records if record["event"] == "operation.completed"
    ]
    assert access["request_id"] == response.headers["x-request-id"]
    assert access["outcome"] == "authentication_required"
    assert access["operation"] == "session.list"
    assert "invalid-credential" not in output
    assert "private-search" not in output
    assert "www-authenticate" not in response.headers


def test_authenticated_bad_input_yields_a_sanitized_validation_error() -> None:
    session = JwtTokenIssuer(JwtSettings()).create_session(UUID(int=5))
    with TestClient(app) as client:
        client.cookies.set("access_token", session.access_token)
        response = client.get("/api/v1/sessions/private-invalid-id")
    assert response.status_code == 422
    assert response.json()["code"] == "invalid_argument"
    assert "private-invalid-id" not in response.text
    assert response.headers["content-type"] == "application/problem+json"


def test_malformed_multipart_keeps_the_authentication_and_problem_contract() -> None:
    session = JwtTokenIssuer(JwtSettings()).create_session(UUID(int=5))
    headers = {"content-type": "multipart/form-data"}
    path = "/api/v1/image-attachments"
    with TestClient(app) as client:
        denied = client.post(path, headers=headers, content=b"malformed")
        client.cookies.set("access_token", session.access_token)
        invalid = client.post(path, headers=headers, content=b"malformed")

    assert denied.status_code == 401
    assert denied.json()["code"] == "authentication_required"
    assert invalid.status_code == 422
    assert invalid.json()["code"] == "invalid_argument"
    assert invalid.headers["content-type"] == "application/problem+json"


def test_request_ids_are_bounded_and_round_trip() -> None:
    with TestClient(app) as client:
        response = client.get("/health", headers={"x-request-id": "test.id-10"})
        assert response.headers["x-request-id"] == "test.id-10"
        response = client.get("/health", headers={"x-request-id": "x" * 129})
        assert len(response.headers["x-request-id"]) == 32


def test_session_streams_are_served_over_one_websocket() -> None:
    document = json.loads(project(export(api), "openrpc"))
    streams = document["x-canon-streams"]
    methods = {method["name"]: method for method in document["methods"]}
    send = methods["session.send_message"]
    assert send["result"]["schema"] == {"type": "null"}
    assert send["x-canon-event"]["$ref"] == "#/components/schemas/SessionStreamEvent"
    assert "session_run_interrupted" in send["x-canon-errors"]
    assert "x-canon-event" not in methods["session.pause_run"]
    assert all(method["x-canon-session"] == "session" for method in methods.values())
    assert streams["open"] == "$/open"
    assert streams["cancel"] == "$/cancel"
    assert streams["event"] == "$/event"
    assert [server["url"] for server in document["servers"]] == [
        "{baseUrl}/api/v1/sessions/rpc"
    ]
    handshake_errors = document["servers"][0]["x-canon-handshake-errors"]
    assert {problem["status"]: problem["code"] for problem in handshake_errors} == {
        401: "authentication_required",
        403: "forbidden_origin",
    }
    assert set(streams["methods"]) == {
        "session.send_message",
        "session.complete_onboarding",
        "session.export_spotify",
        "session.watch_run",
    }
    assert not any(
        "text/event-stream" in str(operation)
        for operation in app.openapi()["paths"].values()
    )


def test_openapi_uses_the_same_cookie_requirements_as_canon(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ACCESS_TOKEN_COOKIE_NAME", "local_access")
    monkeypatch.setenv("JWT_REFRESH_TOKEN_COOKIE_NAME", "local_refresh")
    application = create_api()
    document = create_app(application).openapi()
    schemes = document["components"]["securitySchemes"]
    assert schemes == {
        "access": {"type": "apiKey", "in": "cookie", "name": "local_access"},
        "refresh": {"type": "apiKey", "in": "cookie", "name": "local_refresh"},
    }
    methods = {method.name: method for method in application.plan.methods}
    for path in document["paths"].values():
        for operation in path.values():
            method = methods[operation["operationId"]]
            if method.access is None:
                assert "security" not in operation
            elif method.name == "auth.refresh":
                assert operation["security"] == [{"refresh": []}]
            else:
                assert operation["security"] == [{"access": []}]
    defaults = asgi_app(application).openapi()["components"]["securitySchemes"]
    assert defaults["access"]["name"] == "access_token"
    assert defaults["refresh"]["name"] == "refresh_token"


def test_compiles_canonical_success_response_contracts() -> None:
    document = app.openapi()
    paths = document["paths"]

    assert "/health" in paths
    assert "/api/v1/health" not in paths

    health = document["components"]["schemas"]["HealthResponse"]
    assert health["properties"]["status"]["const"] == "ok"

    pdf = paths["/api/v1/sessions/{session_id}/playlist/pdf"]["get"]["responses"]["200"]
    assert set(pdf["content"]) == {"application/pdf"}
    assert "Content-Disposition" in pdf["headers"]

    pdf_responses = paths["/api/v1/sessions/{session_id}/playlist/pdf"]["get"][
        "responses"
    ]
    assert pdf_responses["401"]["content"]["application/problem+json"]
    assert pdf_responses["404"]["content"]["application/problem+json"]
    assert pdf_responses["403"]["content"]["application/problem+json"]
    assert pdf_responses["400"]["content"]["application/problem+json"]

    redirect = paths["/api/v1/auth/google/login"]["get"]["responses"]["307"]
    assert "content" not in redirect
    assert "Location" in redirect["headers"]

    assert not any(path.endswith("/callback") for path in paths)
    upload = paths["/api/v1/image-attachments"]["post"]["requestBody"]
    assert set(upload["content"]) == {"multipart/form-data"}


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/users/me",
        "/api/v1/sessions/{session_id}",
        "/api/v1/sessions/{session_id}/tracks/{track_id}",
    ],
)
def test_delete_routes_declare_no_content(path: str) -> None:
    responses = app.openapi()["paths"][path]["delete"]["responses"]
    assert "content" not in responses["204"]
