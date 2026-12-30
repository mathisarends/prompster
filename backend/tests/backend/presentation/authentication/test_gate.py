from datetime import UTC, datetime
from unittest.mock import Mock, call
from uuid import UUID

from canon import Application, Feature, contract, inject
from canon.integrations import http
from canon.integrations.fastapi import create_app
from canon.testing import instance
from fastapi.testclient import TestClient

from backend.presentation.authentication import (
    AuthCookieSettings,
    Authentication,
    RefreshingUser,
)
from backend.shared.authentication import (
    AuthenticatedUser,
    SessionExpiredError,
    TokenIssuer,
    TokenPayload,
    TokenType,
)

_USER_ID = UUID(int=7)
_EXPIRES_AT = datetime(2100, 1, 1, tzinfo=UTC)


class _Guarded(Feature, requires=Authentication.signed_in):
    @http.get("/me")
    async def me(self, current_user: AuthenticatedUser = inject()) -> dict[str, str]:
        return {"id": str(current_user.id)}

    @http.get("/ping")
    async def ping(self) -> dict[str, str]:
        return {"status": "ok"}


class _Refresh(Feature):
    @http.get("/refresh")
    @contract(requires=Authentication.refreshing_session)
    async def refresh(self, user: RefreshingUser = inject()) -> dict[str, str]:
        return {"id": str(user.id)}


def _client(tokens: TokenIssuer) -> TestClient:
    settings = Mock(spec=AuthCookieSettings)
    settings.access_token_name = "access"
    settings.refresh_token_name = "refresh"
    api = Application(
        _Guarded,
        _Refresh,
        instance(AuthCookieSettings, settings),
        instance(TokenIssuer, tokens),
    )
    return TestClient(create_app(api))


def _tokens() -> Mock:
    tokens = Mock(spec=TokenIssuer)
    tokens.validate.return_value = TokenPayload(
        user_id=_USER_ID, expires_at=_EXPIRES_AT
    )
    return tokens


def test_injects_the_user_of_the_access_cookie() -> None:
    with _client(_tokens()) as client:
        response = client.get("/me", headers={"cookie": "access=token"})

    assert response.json() == {"id": str(_USER_ID)}


def test_gate_and_route_share_one_token_validation_per_request() -> None:
    tokens = _tokens()
    with _client(tokens) as client:
        client.get("/me", headers={"cookie": "access=token"})

    assert tokens.validate.mock_calls == [call("token", expected_type=TokenType.ACCESS)]


def test_gate_guards_routes_without_a_user_parameter() -> None:
    with _client(_tokens()) as client:
        response = client.get("/ping")

    assert response.status_code == 401
    assert response.json()["code"] == "authentication_required"


def test_rejects_an_expired_access_cookie() -> None:
    tokens = _tokens()
    tokens.validate.side_effect = SessionExpiredError
    with _client(tokens) as client:
        response = client.get("/me", headers={"cookie": "access=token"})

    assert response.status_code == 401


def test_access_cookie_cannot_refresh_a_session() -> None:
    tokens = _tokens()
    with _client(tokens) as client:
        response = client.get("/refresh", headers={"cookie": "access=token"})

    assert response.status_code == 401
    assert response.json()["code"] == "authentication_required"
    tokens.validate.assert_not_called()


def test_injects_the_user_of_the_refresh_cookie() -> None:
    tokens = _tokens()
    with _client(tokens) as client:
        response = client.get("/refresh", headers={"cookie": "refresh=token"})

    assert response.json() == {"id": str(_USER_ID)}
    tokens.validate.assert_called_once_with("token", expected_type=TokenType.REFRESH)
