from fastapi_canon import Feature
from fastapi_canon.integrations.database import Tables

from backend.features.user.infrastructure.di import UserProvider
from backend.features.user.presentation import user_router
from backend.platform.database import AuthIdentityModel, UserModel

feature = Feature(
    name="user",
    routers=[user_router],
    providers=[UserProvider],
    integrations=[Tables(UserModel, AuthIdentityModel)],
)
