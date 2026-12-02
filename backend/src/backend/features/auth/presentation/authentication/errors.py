from fastapi import status
from fastapi_canon import Error


class AuthenticationRequiredError(Exception):
    """Raised when an HTTP request has no usable authentication session."""


class ForbiddenOriginError(Exception):
    """Raised when a WebSocket handshake comes from an origin outside the allowlist."""


AUTHENTICATION_REQUIRED_ERROR = Error(
    AuthenticationRequiredError,
    status=status.HTTP_401_UNAUTHORIZED,
    code="authentication_required",
)
FORBIDDEN_ORIGIN_ERROR = Error(
    ForbiddenOriginError,
    status=status.HTTP_403_FORBIDDEN,
    code="forbidden_origin",
)
