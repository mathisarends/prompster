from fastapi_canon import authenticated

from backend.features.auth.presentation.authentication.errors import (
    AUTHENTICATION_REQUIRED_ERROR,
)
from backend.shared.authentication import AuthenticatedUser

AUTHENTICATED = authenticated(AuthenticatedUser, error=AUTHENTICATION_REQUIRED_ERROR)
