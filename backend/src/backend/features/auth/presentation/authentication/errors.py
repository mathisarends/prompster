from fastapi_canon.error import Forbidden, Unauthenticated


class AuthenticationRequiredError(Exception):
    pass


class ForbiddenOriginError(Exception):
    pass


AUTHENTICATION_REQUIRED_ERROR = Unauthenticated(AuthenticationRequiredError)
FORBIDDEN_ORIGIN_ERROR = Forbidden(ForbiddenOriginError)
