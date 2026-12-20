from backend.features.user.domain import (
    AuthIdentity,
    AuthProvider,
    User,
    UserRepository,
)


async def resolve_oauth_user(
    repository: UserRepository,
    *,
    provider: AuthProvider,
    subject: str,
    display_name: str,
    profile_image_url: str | None,
) -> User:
    user = await repository.get_by_auth_identity(provider=provider, subject=subject)
    if user is None:
        user = User.create(name=display_name, profile_image_url=profile_image_url)
        identity = AuthIdentity.create(
            user_id=user.id,
            provider=provider,
            subject=subject,
        )
        return await repository.create_with_auth_identity(
            user=user, auth_identity=identity
        )

    if profile_image_url is None or user.profile_image_url == profile_image_url:
        return user

    user.profile_image_url = profile_image_url
    return await repository.update(user=user)
