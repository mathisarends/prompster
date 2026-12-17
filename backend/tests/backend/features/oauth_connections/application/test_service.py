import asyncio
import secrets
from uuid import UUID

import pytest
from doubles.oauth_connections import (
    FakeOAuthConnectionRepository,
    FakeSpotifyOAuthProvider,
)

from backend.features.oauth_connections.application import (
    SpotifyOAuthConnectionService,
)
from backend.features.oauth_connections.application.schemas import (
    SpotifyAuthorizationRequest,
    SpotifyCallbackResult,
    SpotifyTokens,
    SpotifyUserProfile,
)
from backend.shared.oauth_provider import OAuthProvider


def _make_provider() -> FakeSpotifyOAuthProvider:
    return FakeSpotifyOAuthProvider(
        tokens=SpotifyTokens(
            access_token="access-1",
            refresh_token="refresh-1",
            expires_in=3600,
            scope="scope-1",
            token_type="Bearer",
        ),
        profile=SpotifyUserProfile(
            spotify_user_id="spotify-user-1",
            is_premium=True,
        ),
    )


class TestSpotifyOAuthConnectionService:
    def test_start_binds_user_id_into_state(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(secrets, "token_urlsafe", lambda _: "nonce-1")
        repository = FakeOAuthConnectionRepository()
        provider = _make_provider()
        service = SpotifyOAuthConnectionService(
            connection_repository=repository,
            spotify_oauth_provider=provider,
        )
        user_id = UUID(int=1)

        result = service.start_connect(user_id=user_id)

        assert isinstance(result, SpotifyAuthorizationRequest)
        assert result.state == f"{user_id}:nonce-1"
        assert provider.received_state == result.state
        assert result.authorization_url.endswith(f"state={result.state}")

    def test_complete_returns_user_mismatch_when_state_user_differs(self) -> None:
        repository = FakeOAuthConnectionRepository()
        provider = _make_provider()
        service = SpotifyOAuthConnectionService(
            connection_repository=repository,
            spotify_oauth_provider=provider,
        )
        state_user_id = UUID(int=2)
        state = f"{state_user_id}:nonce-1"

        result = asyncio.run(
            service.complete_connect(
                authenticated_user_id=UUID(int=3),
                code="code-1",
                state=state,
                error=None,
                expected_oauth_state=state,
            )
        )

        assert result == SpotifyCallbackResult.error(reason="user_mismatch")

    def test_complete_saves_connection_and_returns_success(self) -> None:
        repository = FakeOAuthConnectionRepository()
        provider = _make_provider()
        service = SpotifyOAuthConnectionService(
            connection_repository=repository,
            spotify_oauth_provider=provider,
        )
        user_id = UUID(int=4)
        state = f"{user_id}:nonce-1"

        result = asyncio.run(
            service.complete_connect(
                authenticated_user_id=user_id,
                code="code-1",
                state=state,
                error=None,
                expected_oauth_state=state,
            )
        )

        assert result == SpotifyCallbackResult.success()
        assert provider.received_authorization_code == "code-1"
        assert provider.received_access_token == "access-1"
        [connection] = repository.saved_connections
        assert connection.user_id == user_id
        assert connection.provider == OAuthProvider.SPOTIFY
        assert connection.provider_user_id == "spotify-user-1"
        assert connection.refresh_token == "refresh-1"
        assert connection.is_premium is True
