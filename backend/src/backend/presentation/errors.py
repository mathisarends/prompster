from fastapi_canon.error import Forbidden, Unauthenticated

from backend.shared.authentication import (
    AuthenticationRequiredError,
    ForbiddenOriginError,
    SessionInvalidError,
)

AUTHENTICATION_REQUIRED = Unauthenticated(AuthenticationRequiredError)
FORBIDDEN_ORIGIN = Forbidden(ForbiddenOriginError)
SESSION_INVALID = Unauthenticated(SessionInvalidError, title="Invalid session")
