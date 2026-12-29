from canon.errors import Forbidden, Unauthenticated

from backend.shared.authentication import SessionInvalidError


class AuthenticationRequiredError(Exception):
    pass


class ForbiddenOriginError(Exception):
    pass


AUTHENTICATION_REQUIRED_ERROR = Unauthenticated(AuthenticationRequiredError)
FORBIDDEN_ORIGIN_ERROR = Forbidden(ForbiddenOriginError)

SESSION_INVALID_ERROR = Unauthenticated(SessionInvalidError, title="Invalid session")
