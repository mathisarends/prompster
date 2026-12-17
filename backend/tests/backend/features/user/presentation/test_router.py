import asyncio
from datetime import UTC, datetime
from typing import cast
from uuid import UUID

from backend.features.user.application import UserDeleteInformation, UserService
from backend.features.user.domain import SpotifyAccount, User
from backend.features.user.presentation.router import (
    delete_me,
    get_delete_information,
    get_me,
)
from backend.shared.authentication import AuthenticatedUser


def _signed_in(user_id: UUID) -> AuthenticatedUser:
    return AuthenticatedUser(
        id=user_id, access_expires_at=datetime(2100, 1, 1, tzinfo=UTC)
    )


class _UserServiceStub:
    def __init__(self) -> None:
        self.received_get_me_user_id: UUID | None = None
        self.received_delete_user_id: UUID | None = None
        self.received_delete_information_user_id: UUID | None = None
        self.session_count = 0
        self.user = User.restore(
            id=UUID(int=1),
            name="Mathis",
            spotify=SpotifyAccount.connected_with(is_premium=True),
            created_at=datetime(2026, 1, 1, tzinfo=UTC),
        )

    async def get_me(self, *, user_id: UUID):
        self.received_get_me_user_id = user_id
        return self.user

    async def delete_me(self, *, user_id: UUID) -> None:
        self.received_delete_user_id = user_id

    async def get_delete_information(self, *, user_id: UUID) -> UserDeleteInformation:
        self.received_delete_information_user_id = user_id
        return UserDeleteInformation(session_count=self.session_count)


class TestGetMeRoute:
    def test_get_me_returns_user(self) -> None:
        user_service = _UserServiceStub()
        authenticated_user_id = UUID(int=2)

        response = asyncio.run(
            get_me(
                current_user=_signed_in(authenticated_user_id),
                service=cast(UserService, user_service),
            )
        )

        assert response.id == user_service.user.id
        assert response.name == "Mathis"
        assert response.spotify_connected is True
        assert response.spotify_premium is True
        assert user_service.received_get_me_user_id == authenticated_user_id


class TestDeleteMeRoute:
    def test_delete_me_calls_service_with_authenticated_user_id(self) -> None:
        service = _UserServiceStub()
        authenticated_user_id = UUID(int=3)

        response = asyncio.run(
            delete_me(
                current_user=_signed_in(authenticated_user_id),
                service=cast(UserService, service),
            )
        )

        assert response.status_code == 204
        assert service.received_delete_user_id == authenticated_user_id


class TestGetDeleteInformationRoute:
    def test_get_delete_information_returns_minimal_session_count(self) -> None:
        service = _UserServiceStub()
        service.session_count = 5
        authenticated_user_id = UUID(int=4)

        response = asyncio.run(
            get_delete_information(
                current_user=_signed_in(authenticated_user_id),
                service=cast(UserService, service),
            )
        )

        assert response.session_count == 5
        assert service.received_delete_information_user_id == authenticated_user_id
