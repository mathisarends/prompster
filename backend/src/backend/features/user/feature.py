from fastapi_canon import APIRouter, Feature
from fastapi_canon.integrations.database import Tables

from backend.features.auth.presentation import SESSION_INVALID_ERROR, signed_in
from backend.features.user import presentation
from backend.features.user.infrastructure.di import UserProvider
from backend.features.user.infrastructure.orm import (
    AuthIdentityRow,
    UserRow,
)

router = APIRouter(requires=signed_in, raises=[SESSION_INVALID_ERROR])
router.include_router(presentation.router)

feature = Feature(
    name="user",
    routers=[router],
    providers=[UserProvider],
    integrations=[Tables(UserRow, AuthIdentityRow)],
)
