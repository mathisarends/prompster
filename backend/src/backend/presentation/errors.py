from fastapi_canon.error import Forbidden, Unauthenticated

from backend.shared.authentication import (
    AuthenticationRequiredError,
    ForbiddenOriginError,
    SessionInvalidError,
)

AUTHENTICATION_REQUIRED_ERROR = Unauthenticated(AuthenticationRequiredError)
FORBIDDEN_ORIGIN_ERROR = Forbidden(ForbiddenOriginError)
SESSION_INVALID_ERROR = Unauthenticated(SessionInvalidError, title="Invalid session")
