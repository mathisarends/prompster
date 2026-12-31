from fastapi_canon import Router, WebSocket

from backend.features.auth.presentation import allowed_origin, signed_in
from backend.features.session.presentation.routers.streams import router as streams

router = Router(
    websocket=WebSocket(
        "/sessions/rpc",
        name="session_rpc",
        summary="Session message streams.",
        requires=allowed_origin & signed_in,
    ),
    include=[streams],
)
