from fastapi_canon import WebSocket

from backend.features.auth.presentation import allowed_origin, signed_in
from backend.features.session.presentation.streams import session_namespace

session_socket = WebSocket(
    "/sessions/rpc",
    namespaces=[session_namespace],
    name="session_rpc",
    summary="Session message streams.",
    requires=[allowed_origin, signed_in],
)
