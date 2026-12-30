from canon.errors import Error


class InvalidOAuthStateError(ValueError):
    pass


INVALID_OAUTH_STATE_ERROR = Error(
    InvalidOAuthStateError, title="Could not start sign-in"
)
