from fastapi_canon import Feature

from backend.features.auth.infrastructure.provider import AuthProvider
from backend.features.auth.presentation import router

feature = Feature(
    name="auth",
    routers=[router],
    providers=[AuthProvider],
)
