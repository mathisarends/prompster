from fastapi_canon import Router

from backend.features.auth.presentation import signed_in
from backend.features.session.presentation.routers.attachments import (
    router as attachments,
)
from backend.features.session.presentation.routers.entries import router as entries
from backend.features.session.presentation.routers.session import router as session
from backend.features.session.presentation.routers.sessions import router as sessions

router = Router(
    requires=signed_in,
    include=[
        sessions,
        session,
        attachments,
        entries,
    ],
)
