import asyncio
from uuid import UUID

from doubles.authentication import FakeTokenIssuer
from doubles.users import FakeUserRepository

from backend.features.auth.application.oauth import (
    SpotifyLogin,
    SpotifyLoginProvider,
    SpotifyOAuthFlow,
)
from backend.features.auth.domain import SpotifyIdentity
from backend.features.user.domain import AuthProvider


class _SpotifyLogin(SpotifyLogin):
    def __init__(self) -> None:
        self.connected_user_id: UUID | None = None

    @property
    def identity(self) -> SpotifyIdentity:
        return SpotifyIdentity(subject="spotify-user", display_name="Mathis")

    async def connect(self, *, user_id: UUID) -> None:
        self.connected_user_id = user_id


class _SpotifyLoginProvider(SpotifyLoginProvider):
    def __init__(self) -> None:
        self.login = _SpotifyLogin()

    def build_authorization_url(self, *, state: str) -> str:
        return f"https://example.invalid/auth?state={state}"

    async def authorize(self, *, authorization_code: str) -> SpotifyLogin:
        return self.login


def test_spotify_callback_creates_a_user_without_a_contact_address() -> None:
    repository = FakeUserRepository()
    login_provider = _SpotifyLoginProvider()
    flow = SpotifyOAuthFlow(repository, login_provider, FakeTokenIssuer())

    result = asyncio.run(
        flow.callback(
            code="code",
            state="state",
            error=None,
            expected_oauth_state="state",
        )
    )

    assert result.succeeded is True
    assert repository.user is not None
    assert repository.user.name == "Mathis"
    assert repository.identity is not None
    assert repository.identity.provider == AuthProvider.SPOTIFY
    assert login_provider.login.connected_user_id == repository.user.id
