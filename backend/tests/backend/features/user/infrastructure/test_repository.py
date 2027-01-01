import asyncio
from unittest.mock import Mock

from sqlalchemy.ext.asyncio import AsyncSession

from backend.features.user.domain import (
    AuthIdentity,
    AuthProvider,
    User,
)
from backend.features.user.infrastructure.models import (
    AuthIdentityRow,
    UserRow,
)
from backend.features.user.infrastructure.repository import SqlUserRepository


def test_create_with_auth_identity_flushes_user_before_identity_insert() -> None:
    session = Mock(spec_set=AsyncSession)

    repository = SqlUserRepository(session=session)  # type: ignore[arg-type] -- The mock records persistence calls without a database.
    user = User.create(
        name="Mathis",
        profile_image_url="https://example.com/avatar.jpg",
    )
    auth_identity = AuthIdentity.create(
        user_id=user.id,
        provider=AuthProvider.GOOGLE,
        subject="google-subject-1",
    )

    created_user = asyncio.run(
        repository.create_with_auth_identity(user=user, auth_identity=auth_identity)
    )

    assert isinstance(session.add.call_args_list[0].args[0], UserRow)
    assert isinstance(session.add.call_args_list[1].args[0], AuthIdentityRow)
    assert session.mock_calls[0][0] == "add"
    assert session.mock_calls[1][0] == "flush"
    assert session.mock_calls[2][0] == "add"
    assert session.mock_calls[3][0] == "flush"
    assert session.mock_calls[4][0] == "refresh"
    assert session.flush.await_count == 2
    assert created_user.id == user.id
    created_user_model = session.add.call_args_list[0].args[0]
    assert created_user_model.profile_image_url == "https://example.com/avatar.jpg"
