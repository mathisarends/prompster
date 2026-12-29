from canon import Feature, inject
from canon.integrations import http
from fastapi import status

from backend.features.user.application import UserService
from backend.features.user.presentation.mapper import to_user_me_response
from backend.features.user.presentation.schema import (
    UserDeleteInformationResponse,
    UserMeResponse,
)
from backend.presentation.authentication import SESSION_INVALID_ERROR, Authentication
from backend.shared.authentication import AuthenticatedUser


class Users(Feature, requires=Authentication.signed_in, raises=[SESSION_INVALID_ERROR]):
    current_user = inject(AuthenticatedUser)
    service = inject(UserService)

    @http.get("/api/v1/users/me")
    async def get_me(self) -> UserMeResponse:
        user = await self.service.get_me(user_id=self.current_user.id)
        return to_user_me_response(user=user)

    @http.get("/api/v1/users/me/delete-information")
    async def get_delete_information(self) -> UserDeleteInformationResponse:
        delete_information = await self.service.get_delete_information(
            user_id=self.current_user.id
        )
        return UserDeleteInformationResponse(
            session_count=delete_information.session_count,
        )

    @http.delete("/api/v1/users/me", status_code=status.HTTP_204_NO_CONTENT)
    async def delete_me(self) -> None:
        await self.service.delete_me(user_id=self.current_user.id)
