from fastapi_canon import Feature

from backend.features.auth.infrastructure.di import AuthProvider
from backend.features.auth.presentation import AUTH_ERRORS, auth_router
from backend.features.auth.presentation.authentication import AuthenticationProvider

feature = Feature(
    name="auth",
    routers=[auth_router],
    errors=AUTH_ERRORS,
    providers=[AuthProvider, AuthenticationProvider],
)
