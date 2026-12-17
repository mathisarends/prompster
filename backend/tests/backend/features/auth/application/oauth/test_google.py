import asyncio

from doubles.authentication import FakeTokenIssuer
from doubles.users import FakeUserRepository

from backend.features.auth.application import GoogleOAuthFlow, GoogleOAuthProvider
from backend.features.auth.domain import GoogleIdentity
from backend.features.user.domain import AuthProvider


class _GoogleProvider(GoogleOAuthProvider):
    def build_authorization_url(self, *, state: str) -> str:
        return f"https://example.invalid/auth?state={state}"

    async def exchange_code_for_identity(
        self, *, authorization_code: str
    ) -> GoogleIdentity:
        return GoogleIdentity(subject="google-subject", name="Mathis")


def test_google_callback_creates_a_user_without_a_contact_address() -> None:
    repository = FakeUserRepository()
    flow = GoogleOAuthFlow(repository, _GoogleProvider(), FakeTokenIssuer())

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
    assert repository.identity.provider == AuthProvider.GOOGLE
