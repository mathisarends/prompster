from fastapi import status
from fastapi_canon import Error

from backend.shared.authentication import SessionInvalidError

SESSION_INVALID_ERROR = Error(
    error=SessionInvalidError,
    status=status.HTTP_401_UNAUTHORIZED,
    code="session_invalid",
    title="Invalid session",
)
