from fastapi_canon import CanonResponse, Inject, Router

from backend.features.user.application import UserService
from backend.features.user.presentation.mapper import to_user_me_response
from backend.features.user.presentation.schemas import (
    UserDeleteInformationResponse,
    UserMeResponse,
)
from backend.presentation import SESSION_INVALID_ERROR, signed_in
from backend.shared.authentication import AuthenticatedUser

router = Router(
    namespace="users",
    prefix="/users",
    tags=["users"],
    requires=signed_in,
    raises=[SESSION_INVALID_ERROR],
)


@router.get("/me")
async def get_me(
    current_user: Inject[AuthenticatedUser],
    service: Inject[UserService],
) -> UserMeResponse:
    user = await service.get_me(user_id=current_user.id)
    return to_user_me_response(user=user)


@router.get("/me/delete-information")
async def get_delete_information(
    current_user: Inject[AuthenticatedUser],
    service: Inject[UserService],
) -> UserDeleteInformationResponse:
    delete_information = await service.get_delete_information(user_id=current_user.id)
    return UserDeleteInformationResponse(
        session_count=delete_information.session_count,
    )


@router.delete("/me", response=CanonResponse.empty())
async def delete_me(
    current_user: Inject[AuthenticatedUser],
    service: Inject[UserService],
) -> None:
    await service.delete_me(user_id=current_user.id)
