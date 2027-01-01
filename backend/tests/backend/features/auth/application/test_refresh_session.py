import asyncio
from uuid import UUID

import pytest
from doubles.authentication import FakeTokenIssuer
from doubles.users import FakeUserRepository

from backend.features.auth.application import (
    RefreshSession,
)
from backend.features.user.domain import User
from backend.shared.authentication import (
    AuthSession,
    SessionInvalidError,
)


class TestRefreshSession:
    def test_handle_raises_when_user_does_not_exist(self) -> None:
        repository = FakeUserRepository()
        handler = RefreshSession(
            user_repository=repository, token_issuer=FakeTokenIssuer()
        )

        with pytest.raises(SessionInvalidError, match="Invalid user"):
            asyncio.run(handler(user_id=UUID(int=1)))

    def test_handle_returns_new_auth_session_for_existing_user(self) -> None:
        user = User.create(
            name="Mathis",
        )
        handler = RefreshSession(
            user_repository=FakeUserRepository(user), token_issuer=FakeTokenIssuer()
        )

        result = asyncio.run(handler(user_id=user.id))

        assert result == AuthSession(
            access_token=f"access-{user.id}",
            refresh_token=f"refresh-{user.id}",
        )
