from fastapi_canon import Router, WebSocket

from backend.features.session.presentation.routers.streams import router as streams
from backend.presentation import allowed_origin, signed_in

router = Router(
    websocket=WebSocket(
        "/sessions/rpc",
        name="session_rpc",
        summary="Session message streams.",
        requires=allowed_origin & signed_in,
    ),
    include=[streams],
)
