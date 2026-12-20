from contextlib import closing

import pytest
from fastapi.testclient import TestClient
from fastapi_canon import export_contracts

from backend.main import app


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/v1/users/me"),
        ("GET", "/api/v1/sessions"),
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


def test_session_streams_are_served_over_one_websocket() -> None:
    openrpc = export_contracts(app, kinds=("openrpc",)).openrpc
    cancels = {stream["cancel"] for stream in openrpc["x-rpc-streams"]}

    assert [server["url"] for server in openrpc["servers"]] == [
        "{baseUrl}/api/v1/sessions/rpc"
    ]
    assert cancels == {
        "session.send_message.cancel",
        "session.complete_onboarding.cancel",
        "session.export_spotify.cancel",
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

    empty = paths["/api/v1/sessions/{session_id}"]["delete"]["responses"]["204"]
    assert "content" not in empty

    redirect = paths["/api/v1/auth/google/login"]["get"]["responses"]["307"]
    assert "content" not in redirect
    assert "Location" in redirect["headers"]

    assert "x-fastapi-canon" not in str(document)
