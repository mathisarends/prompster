import asyncio
from datetime import UTC, datetime
from uuid import UUID

import pytest
from doubles.oauth_connections import (
    FakeOAuthConnectionRepository,
    FakeSpotifyOAuthProvider,
)

from backend.features.oauth_connections.application import (
    GetSpotifyAccessToken,
    SpotifyConnectionNotFoundError,
    SpotifyTokenRevokedError,
    SpotifyTokens,
)
from backend.features.oauth_connections.domain import OAuthConnection
from backend.shared.oauth_provider import OAuthProvider

_TEST_TIME = datetime(2024, 1, 1, tzinfo=UTC)


def _make_connection(*, refresh_token: str) -> OAuthConnection:
    return OAuthConnection.restore(
        id=UUID(int=1),
        created_at=_TEST_TIME,
        user_id=UUID(int=2),
        provider=OAuthProvider.SPOTIFY,
        provider_user_id="spotify-user-1",
        refresh_token=refresh_token,
        scope="scope-1",
        connected_at=_TEST_TIME,
    )


def _make_tokens() -> SpotifyTokens:
    return SpotifyTokens(
        access_token="access-1",
        refresh_token=None,
        expires_in=3600,
        scope="scope-1",
        token_type="Bearer",
    )


class TestSpotifyTokenService:
    def test_get_valid_access_token_raises_when_connection_missing(self) -> None:
        repository = FakeOAuthConnectionRepository()
        provider = FakeSpotifyOAuthProvider(tokens=_make_tokens())
        service = GetSpotifyAccessToken(
            connection_repository=repository,
            spotify_oauth_provider=provider,
        )

        with pytest.raises(SpotifyConnectionNotFoundError):
            asyncio.run(service(user_id=UUID(int=3)))

    def test_get_valid_access_token_deletes_connection_when_refresh_revoked(
        self,
    ) -> None:
        connection = _make_connection(refresh_token="refresh-1")
        repository = FakeOAuthConnectionRepository(connection)
        provider = FakeSpotifyOAuthProvider(
            tokens=_make_tokens(),
            refresh_error=ValueError("invalid_grant"),
        )
        service = GetSpotifyAccessToken(
            connection_repository=repository,
            spotify_oauth_provider=provider,
        )

        with pytest.raises(SpotifyTokenRevokedError):
            asyncio.run(service(user_id=connection.user_id))

        assert repository.connection is None

    def test_get_valid_access_token_rotates_refresh_token_when_returned(self) -> None:
        connection = _make_connection(refresh_token="refresh-1")
        repository = FakeOAuthConnectionRepository(connection)
        provider = FakeSpotifyOAuthProvider(
            tokens=SpotifyTokens(
                access_token="access-2",
                refresh_token="refresh-2",
                expires_in=3000,
                scope="scope-2",
                token_type="Bearer",
            )
        )
        service = GetSpotifyAccessToken(
            connection_repository=repository,
            spotify_oauth_provider=provider,
        )

        token = asyncio.run(service(user_id=connection.user_id))

        assert token.access_token == "access-2"
        assert token.expires_in == 3000
        assert token.scope == "scope-2"
        assert provider.received_refresh_token == "refresh-1"
        assert repository.saved_connections == [connection]
        assert connection.refresh_token == "refresh-2"
