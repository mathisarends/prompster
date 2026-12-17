from uuid import UUID

from backend.shared.authentication import (
    AuthSession,
    TokenIssuer,
    TokenPayload,
    TokenType,
)


class FakeTokenIssuer(TokenIssuer):
    def create_session(self, user_id: UUID) -> AuthSession:
        return AuthSession(
            access_token=f"access-{user_id}",
            refresh_token=f"refresh-{user_id}",
        )

    def validate(
        self, token: str, expected_type: TokenType = TokenType.ACCESS
    ) -> TokenPayload:
        raise AssertionError("FakeTokenIssuer only creates sessions")
