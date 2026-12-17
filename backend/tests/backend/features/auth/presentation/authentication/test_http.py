from datetime import UTC, datetime
from unittest.mock import Mock, call
from uuid import UUID

from dishka import Provider, Scope, provide
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastapi_canon import APIRouter, Composition, Feature, Inject

from backend.features.auth.presentation.authentication import (
    AUTHENTICATED,
    AUTHENTICATION_REQUIRED_ERROR,
    AuthCookieSettings,
    AuthenticationProvider,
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

guarded = APIRouter(policy=AUTHENTICATED)
open_router = APIRouter()


@guarded.get("/me")
async def me(current_user: Inject[AuthenticatedUser]) -> dict[str, str]:
    return {"id": str(current_user.id)}


@guarded.get("/ping")
async def ping() -> dict[str, str]:
    return {"status": "ok"}


@open_router.get("/refresh")
async def refresh(user: Inject[RefreshingUser]) -> dict[str, str]:
    return {"id": str(user.id)}


def _client(tokens: TokenIssuer) -> TestClient:
    class Settings(Provider):
        @provide(scope=Scope.APP)
        def cookies(self) -> AuthCookieSettings:
            settings = Mock(spec=AuthCookieSettings)
            settings.access_token_name = "access"
            settings.refresh_token_name = "refresh"
            return settings

        @provide(scope=Scope.APP)
        def tokens(self) -> TokenIssuer:
            return tokens

    feature = Feature(
        name="probe",
        routers=[guarded, open_router],
        errors=[AUTHENTICATION_REQUIRED_ERROR],
        providers=[Settings(), AuthenticationProvider()],
    )
    return TestClient(Composition(features=[feature]).build(FastAPI()))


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


def test_policy_and_route_share_one_token_validation_per_request() -> None:
    tokens = _tokens()
    with _client(tokens) as client:
        client.get("/me", headers={"cookie": "access=token"})

    assert tokens.validate.mock_calls == [call("token", expected_type=TokenType.ACCESS)]


def test_policy_guards_routes_without_a_user_parameter() -> None:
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


def test_injects_the_user_of_the_refresh_cookie() -> None:
    tokens = _tokens()
    with _client(tokens) as client:
        response = client.get("/refresh", headers={"cookie": "refresh=token"})

    assert response.json() == {"id": str(_USER_ID)}
    tokens.validate.assert_called_once_with("token", expected_type=TokenType.REFRESH)
