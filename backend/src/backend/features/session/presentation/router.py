from fastapi_canon import APIRouter

from backend.features.auth.presentation import signed_in
from backend.features.session.presentation import attachments
from backend.features.session.presentation.sessions.router import (
    session_router,
    session_schema_router,
    sessions_router,
)

router = APIRouter(requires=signed_in)
router.include_routers(
    sessions_router,
    session_router,
    attachments.router,
    session_schema_router,
)
