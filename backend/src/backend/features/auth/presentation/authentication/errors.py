from fastapi import status
from fastapi_canon import Error


class AuthenticationRequiredError(Exception):
    pass


class ForbiddenOriginError(Exception):
    pass


AUTHENTICATION_REQUIRED_ERROR = Error(
    error=AuthenticationRequiredError,
    status=status.HTTP_401_UNAUTHORIZED,
    code="authentication_required",
)
FORBIDDEN_ORIGIN_ERROR = Error(
    error=ForbiddenOriginError,
    status=status.HTTP_403_FORBIDDEN,
    code="forbidden_origin",
)
