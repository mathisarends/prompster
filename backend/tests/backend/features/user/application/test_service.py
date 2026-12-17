import asyncio
from uuid import UUID

import pytest
from doubles.users import FakeUserRepository

from backend.features.user.application import UserService
from backend.features.user.domain import SpotifyAccount, User
from backend.shared.authentication import SessionInvalidError


class TestUserService:
    def test_get_me_raises_when_user_is_missing(self) -> None:
        repository = FakeUserRepository()
        service = UserService(user_repository=repository)

        with pytest.raises(SessionInvalidError, match="Invalid user"):
            asyncio.run(service.get_me(user_id=UUID(int=1)))

    def test_get_me_returns_user_and_spotify_status_when_existing(self) -> None:
        user = User.create(
            name="Mathis",
            spotify=SpotifyAccount.connected_with(is_premium=True),
        )
        repository = FakeUserRepository(user)
        service = UserService(user_repository=repository)

        result = asyncio.run(service.get_me(user_id=user.id))

        assert result is user
        assert result.spotify.connected is True
        assert result.spotify.is_premium is True

    def test_delete_me_raises_when_user_is_missing(self) -> None:
        repository = FakeUserRepository()
        service = UserService(user_repository=repository)

        with pytest.raises(SessionInvalidError, match="Invalid user"):
            asyncio.run(service.delete_me(user_id=UUID(int=2)))

    def test_delete_me_deletes_existing_user(self) -> None:
        user = User.create(
            name="Mathis",
        )
        repository = FakeUserRepository(user)
        service = UserService(user_repository=repository)

        asyncio.run(service.delete_me(user_id=user.id))

        assert repository.user is None

    def test_get_delete_information_raises_when_user_is_missing(self) -> None:
        repository = FakeUserRepository()
        service = UserService(user_repository=repository)

        with pytest.raises(SessionInvalidError, match="Invalid user"):
            asyncio.run(service.get_delete_information(user_id=UUID(int=3)))

    def test_get_delete_information_returns_session_count(self) -> None:
        user = User.create(
            name="Mathis",
        )
        repository = FakeUserRepository(user, session_count=7)
        service = UserService(user_repository=repository)

        result = asyncio.run(service.get_delete_information(user_id=user.id))

        assert result.session_count == 7
