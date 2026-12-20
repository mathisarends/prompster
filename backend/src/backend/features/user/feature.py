from fastapi_canon import APIRouter, Feature
from fastapi_canon.integrations.database import Tables

from backend.features.auth.presentation.authentication import AUTHENTICATED
from backend.features.user.infrastructure.di import UserProvider
from backend.features.user.infrastructure.orm import (
    AuthIdentityRow,
    UserRow,
)
from backend.features.user.presentation import user_router

feature = Feature(
    name="user",
    routers=[APIRouter(requires=AUTHENTICATED, include=[user_router])],
    providers=[UserProvider],
    integrations=[Tables(UserRow, AuthIdentityRow)],
)
