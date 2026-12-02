from collections.abc import AsyncIterator

from fastapi_canon import APIRouter, Inject
from fastapi_canon.integrations.websockets import RpcChannel

from backend.features.auth.presentation.authentication import AUTHENTICATED_WEBSOCKET
from backend.features.session.application import (
    Conversation,
    RunCommand,
    SpotifyExport,
)
from backend.features.session.presentation.errors import (
    INVALID_IMAGE_ATTACHMENT_ERROR,
    INVALID_SESSION_PHASE_TRANSITION_ERROR,
    PENDING_TOOL_CALLS_ERROR,
    SESSION_ACCESS_DENIED_ERROR,
    SESSION_EXPORT_REQUIRES_SPOTIFY_CONNECTION_ERROR,
    SESSION_NOT_FOUND_ERROR,
    SESSION_PLAYLIST_EMPTY_ERROR,
    SESSION_PLAYLIST_MISSING_SPOTIFY_TRACKS_ERROR,
    SESSION_RUN_IN_PROGRESS_ERROR,
)
from backend.features.session.presentation.mapper import (
    to_session_image_attachment_references,
    to_session_message_attachments,
)
from backend.features.session.presentation.schemas import (
    CompleteOnboardingParams,
    ExportSpotifyParams,
    SendMessageParams,
    SessionRunParams,
)
from backend.features.session.presentation.streams.events import SessionStreamEvent
from backend.features.session.presentation.streams.spotify_export import (
    SpotifyExportEvent,
    spotify_export_events,
)
from backend.features.session.presentation.streams.stream import session_events
from backend.shared.authentication import AuthenticatedUser

# Canon turns each declaration into its own RPC error type, so an error that
# several streams raise is declared once here instead of on each stream.
session_channel = RpcChannel(
    namespace="session",
    raises=(
        SESSION_NOT_FOUND_ERROR,
        SESSION_ACCESS_DENIED_ERROR,
        SESSION_RUN_IN_PROGRESS_ERROR,
    ),
)


@session_channel.stream(
    raises=(
        PENDING_TOOL_CALLS_ERROR,
        INVALID_IMAGE_ATTACHMENT_ERROR,
    ),
)
async def send_message(
    params: SendMessageParams,
    current_user: Inject[AuthenticatedUser],
    conversations: Inject[Conversation],
) -> AsyncIterator[SessionStreamEvent]:
    """Send a message and stream the resulting session updates."""
    events = conversations.send_message(
        session_id=params.session_id,
        user_id=current_user.id,
        content=params.content,
        model_id=params.model_id,
        attachments=to_session_message_attachments(params.attachments),
        image_attachments=to_session_image_attachment_references(
            params.image_attachments
        ),
    )
    async for event in session_events(events):
        yield event


@session_channel.stream(raises=(INVALID_SESSION_PHASE_TRANSITION_ERROR,))
async def complete_onboarding(
    params: CompleteOnboardingParams,
    current_user: Inject[AuthenticatedUser],
    conversations: Inject[Conversation],
) -> AsyncIterator[SessionStreamEvent]:
    """Complete onboarding and stream the resulting session updates."""
    events = conversations.complete_onboarding(
        session_id=params.session_id,
        user_id=current_user.id,
        model_id=params.model_id,
    )
    async for event in session_events(events):
        yield event


@session_channel.stream(
    raises=(
        SESSION_PLAYLIST_EMPTY_ERROR,
        SESSION_PLAYLIST_MISSING_SPOTIFY_TRACKS_ERROR,
        SESSION_EXPORT_REQUIRES_SPOTIFY_CONNECTION_ERROR,
    ),
)
async def export_spotify(
    params: ExportSpotifyParams,
    current_user: Inject[AuthenticatedUser],
    exporter: Inject[SpotifyExport],
) -> AsyncIterator[SpotifyExportEvent]:
    """Export the session playlist with retry updates and the final playlist."""
    events = spotify_export_events(
        exporter, session_id=params.session_id, user_id=current_user.id
    )
    async for event in events:
        yield event


# A turn lives as long as the stream that started it, so these reach it only
# over the socket that streams it. Each is a no-op when the session runs no
# turn; the stream reports what the command changed.


@session_channel.method(idempotent=True)
async def stop_run(
    params: SessionRunParams,
    current_user: Inject[AuthenticatedUser],
    conversations: Inject[Conversation],
) -> None:
    """Stop the running turn now, cancelling its current step."""
    await conversations.control_run(
        session_id=params.session_id,
        user_id=current_user.id,
        command=RunCommand.STOP,
    )


@session_channel.method
async def pause_run(
    params: SessionRunParams,
    current_user: Inject[AuthenticatedUser],
    conversations: Inject[Conversation],
) -> None:
    """Pause the running turn once its current step ends."""
    await conversations.control_run(
        session_id=params.session_id,
        user_id=current_user.id,
        command=RunCommand.PAUSE,
    )


@session_channel.method
async def resume_run(
    params: SessionRunParams,
    current_user: Inject[AuthenticatedUser],
    conversations: Inject[Conversation],
) -> None:
    """Resume a paused turn."""
    await conversations.control_run(
        session_id=params.session_id,
        user_id=current_user.id,
        command=RunCommand.RESUME,
    )


# One authenticated socket per client multiplexes every session stream; each
# stream names its session in its params. Canon gives every message stream its
# own dependency scope, so a stream holds one transaction until it ends.
session_rpc_router = APIRouter(
    prefix="/sessions",
    tags=["session-rpc"],
    websocket_policy=AUTHENTICATED_WEBSOCKET,
)
session_rpc_router.include_channel(
    session_channel,
    path="/rpc",
    name="session_rpc",
    summary="Session message streams.",
)
