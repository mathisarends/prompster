from fastapi_canon import Feature
from fastapi_canon.integrations.database import Tables

from backend.features.user.infrastructure.models import (
    AuthIdentityRow,
    UserRow,
)
from backend.features.user.infrastructure.provider import UserProvider
from backend.features.user.presentation import router

feature = Feature(
    name="user",
    routers=[router],
    providers=[UserProvider],
    integrations=[Tables(UserRow, AuthIdentityRow)],
)
