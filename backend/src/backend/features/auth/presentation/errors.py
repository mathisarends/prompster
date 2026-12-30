from fastapi_canon.error import Unauthenticated

from backend.shared.authentication import SessionInvalidError

SESSION_INVALID_ERROR = Unauthenticated(SessionInvalidError, title="Invalid session")
