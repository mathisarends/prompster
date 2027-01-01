import asyncio
from unittest.mock import create_autospec

import pytest

from backend.features.auth.application.oauth.profile import resolve_oauth_user
from backend.features.user.domain import (
    AuthProvider,
    User,
    UserRepository,
)


@pytest.mark.parametrize(
    "image_url",
    [pytest.param(None, id="absent"), pytest.param("old.jpg", id="unchanged")],
)
def test_existing_profile_keeps_its_image_without_a_write(
    image_url: str | None,
) -> None:
    user = User.create(name="Existing", profile_image_url="old.jpg")
    repository = create_autospec(UserRepository, instance=True)
    repository.get_by_auth_identity.return_value = user

    result = asyncio.run(
        resolve_oauth_user(
            repository,
            provider=AuthProvider.SPOTIFY,
            subject="spotify-user",
            display_name="New name",
            profile_image_url=image_url,
        )
    )

    assert result is user
    assert result.profile_image_url == "old.jpg"
    assert result.name == "Existing"
    repository.update.assert_not_awaited()
    repository.create_with_auth_identity.assert_not_awaited()


def test_existing_profile_persists_a_changed_image() -> None:
    user = User.create(name="Existing", profile_image_url="old.jpg")
    repository = create_autospec(UserRepository, instance=True)
    repository.get_by_auth_identity.return_value = user
    repository.update.return_value = user

    result = asyncio.run(
        resolve_oauth_user(
            repository,
            provider=AuthProvider.GOOGLE,
            subject="google-user",
            display_name="New name",
            profile_image_url="new.jpg",
        )
    )

    repository.get_by_auth_identity.assert_awaited_once_with(
        provider=AuthProvider.GOOGLE, subject="google-user"
    )
    repository.update.assert_awaited_once_with(user=user)
    assert result.id == user.id
    assert result.profile_image_url == "new.jpg"
    assert result.name == "Existing"
