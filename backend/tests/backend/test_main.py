import logging
from contextlib import closing

import pytest
from fastapi.testclient import TestClient
from fastapi_canon import export_contracts, inspect_app

from backend.env import EnvSettings
from backend.main import app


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
    with closing(TestClient(app)) as client:
        response = client.request(method, path)

    assert response.status_code == 401
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["code"] == "authentication_required"


def test_only_probes_sign_in_and_model_options_are_public() -> None:
    public = {
        operation.operation_id
        for feature in inspect_app(app).features
        for operation in (*feature.operations, *feature.websocket_operations)
        if not operation.gates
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
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, logger="fastapi_canon.access")
    with closing(TestClient(app)) as client:
        response = client.get(
            "/api/v1/sessions?q=private-search",
            headers={
                "origin": EnvSettings().frontend_base_url,
                "cookie": "access_token=invalid-credential",
            },
        )

    assert response.status_code == 401
    assert "X-Request-ID" in response.headers["access-control-expose-headers"]
    [access] = [
        record for record in caplog.records if record.name == "fastapi_canon.access"
    ]
    assert access.request_id == response.headers["x-request-id"]
    assert access.problem_code == "authentication_required"
    assert access.operation == "session.list"
    assert "invalid-credential" not in str(vars(access))
    assert "private-search" not in str(vars(access))


def test_session_streams_are_served_over_one_websocket() -> None:
    openrpc = export_contracts(app, kinds=("openrpc",)).openrpc
    cancels = {stream["cancel"] for stream in openrpc["x-canon-streams"]}

    assert [server["url"] for server in openrpc["servers"]] == [
        "{baseUrl}/api/v1/sessions/rpc"
    ]
    handshake_errors = openrpc["servers"][0]["x-canon-handshake-errors"]
    assert {problem["status"]: problem["code"] for problem in handshake_errors} == {
        401: "authentication_required",
        403: "forbidden_origin",
    }
    assert cancels == {
        "session.send_message.cancel",
        "session.complete_onboarding.cancel",
        "session.export_spotify.cancel",
        "session.watch_run.cancel",
    }
    assert not any(
        "text/event-stream" in str(operation)
        for operation in app.openapi()["paths"].values()
    )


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

    assert "x-fastapi-canon" not in str(document)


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
