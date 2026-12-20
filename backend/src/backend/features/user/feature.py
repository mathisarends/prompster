from fastapi_canon import APIRouter, Feature
from fastapi_canon.integrations.database import Tables

from backend.features.auth.presentation.authentication import signed_in
from backend.features.auth.presentation.errors import SESSION_INVALID_ERROR
from backend.features.user.infrastructure.di import UserProvider
from backend.features.user.infrastructure.orm import (
    AuthIdentityRow,
    UserRow,
)
from backend.features.user.presentation import user_router

router = APIRouter(requires=signed_in, raises=[SESSION_INVALID_ERROR])
router.include_router(user_router)

feature = Feature(
    name="user",
    routers=[router],
    providers=[UserProvider],
    integrations=[Tables(UserRow, AuthIdentityRow)],
)
