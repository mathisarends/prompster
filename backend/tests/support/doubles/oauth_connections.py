from uuid import UUID

from backend.features.oauth_connections.application import (
    SpotifyOAuthProvider,
    SpotifyTokens,
    SpotifyUserProfile,
)
from backend.features.oauth_connections.domain import (
    OAuthConnection,
    OAuthConnectionRepository,
)
from backend.shared.oauth_provider import OAuthProvider


class FakeOAuthConnectionRepository(OAuthConnectionRepository):
    def __init__(self, connection: OAuthConnection | None = None) -> None:
        self.connection = connection
        self.saved_connections: list[OAuthConnection] = []

    async def get(
        self, *, user_id: UUID, provider: OAuthProvider
    ) -> OAuthConnection | None:
        return self.connection if self._holds(user_id, provider) else None

    async def save(self, *, connection: OAuthConnection) -> OAuthConnection:
        self.connection = connection
        self.saved_connections.append(connection)
        return connection

    async def delete(self, *, user_id: UUID, provider: OAuthProvider) -> bool:
        if not self._holds(user_id, provider):
            return False
        self.connection = None
        return True

    async def exists(self, *, user_id: UUID, provider: OAuthProvider) -> bool:
        return self._holds(user_id, provider)

    def _holds(self, user_id: UUID, provider: OAuthProvider) -> bool:
        return (
            self.connection is not None
            and self.connection.user_id == user_id
            and self.connection.provider == provider
        )


class FakeSpotifyOAuthProvider(SpotifyOAuthProvider):
    def __init__(
        self,
        *,
        tokens: SpotifyTokens,
        profile: SpotifyUserProfile | None = None,
        refresh_error: Exception | None = None,
    ) -> None:
        self._tokens = tokens
        self._profile = profile
        self._refresh_error = refresh_error
        self.received_state: str | None = None
        self.received_authorization_code: str | None = None
        self.received_access_token: str | None = None
        self.received_refresh_token: str | None = None

    def build_authorization_url(self, *, state: str) -> str:
        self.received_state = state
        return f"https://example.invalid/authorize?state={state}"

    async def exchange_code_for_tokens(
        self, *, authorization_code: str
    ) -> SpotifyTokens:
        self.received_authorization_code = authorization_code
        return self._tokens

    async def fetch_spotify_user_profile(
        self, *, access_token: str
    ) -> SpotifyUserProfile:
        self.received_access_token = access_token
        assert self._profile is not None, "this scenario configured no profile"
        return self._profile

    async def refresh_access_token(self, *, refresh_token: str) -> SpotifyTokens:
        self.received_refresh_token = refresh_token
        if self._refresh_error is not None:
            raise self._refresh_error
        return self._tokens
