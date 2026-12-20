from fastapi_canon import Feature

from backend.features.auth.infrastructure.di import AuthProvider
from backend.features.auth.presentation import AUTH_ERRORS, router

feature = Feature(
    name="auth",
    routers=[router],
    errors=AUTH_ERRORS,
    providers=[AuthProvider],
)
