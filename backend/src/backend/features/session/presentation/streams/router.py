from collections.abc import AsyncIterator
from uuid import UUID

from canon import Feature, contract, inject
from canon.integrations import ws

from backend.features.session.application import (
    RunCommand,
    SpotifyExport,
    Turns,
)
from backend.features.session.presentation.attachments import (
    to_session_image_attachment_references,
    to_session_message_attachments,
)
from backend.features.session.presentation.errors import (
    INVALID_IMAGE_ATTACHMENT_ERROR,
    INVALID_SESSION_PHASE_TRANSITION_ERROR,
    NO_CURRENT_ASSISTANT_MESSAGE_ERROR,
    NO_PENDING_TOOL_CALL_SEQUENCE_ERROR,
    PENDING_TOOL_CALLS_ERROR,
    PLAYLIST_TRACK_LIMIT_EXCEEDED_ERROR,
    PLAYLIST_TRACK_NOT_FOUND_ERROR,
    SESSION_ACCESS_DENIED_ERROR,
    SESSION_EXPORT_REQUIRES_SPOTIFY_CONNECTION_ERROR,
    SESSION_NOT_FOUND_ERROR,
    SESSION_PLAYLIST_EMPTY_ERROR,
    SESSION_PLAYLIST_MISSING_SPOTIFY_TRACKS_ERROR,
    SESSION_RUN_FAILED_ERROR,
    SESSION_RUN_IN_PROGRESS_ERROR,
    SESSION_RUN_INTERRUPTED_ERROR,
    TOOL_CALL_ALREADY_RESOLVED_ERROR,
    TOOL_CALL_NOT_FOUND_ERROR,
)
from backend.features.session.presentation.identifiers import SessionId
from backend.features.session.presentation.streams.events import SessionStreamEvent
from backend.features.session.presentation.streams.schema import (
    SendMessageParams,
)
from backend.features.session.presentation.streams.spotify_export import (
    SpotifyExportEvent,
    spotify_export_events,
)
from backend.features.session.presentation.streams.stream import session_events
from backend.presentation.authentication import Authentication
from backend.shared.authentication import AuthenticatedUser

_socket = ws.Session("/api/v1/sessions/rpc", requires=Authentication.socket_user)
_RUNNING_TURN_ERRORS = (
    SESSION_RUN_FAILED_ERROR,
    SESSION_RUN_INTERRUPTED_ERROR,
    PLAYLIST_TRACK_LIMIT_EXCEEDED_ERROR,
    PLAYLIST_TRACK_NOT_FOUND_ERROR,
    NO_CURRENT_ASSISTANT_MESSAGE_ERROR,
    NO_PENDING_TOOL_CALL_SEQUENCE_ERROR,
    TOOL_CALL_ALREADY_RESOLVED_ERROR,
    TOOL_CALL_NOT_FOUND_ERROR,
)
_AGENT_RUN_ERRORS = (SESSION_RUN_IN_PROGRESS_ERROR, *_RUNNING_TURN_ERRORS)


class SessionStreams(
    Feature,
    name="session",
    raises=[SESSION_NOT_FOUND_ERROR, SESSION_ACCESS_DENIED_ERROR],
):
    current_user = inject(AuthenticatedUser)

    @_socket.stream()
    @contract(
        raises=(
            PENDING_TOOL_CALLS_ERROR,
            INVALID_IMAGE_ATTACHMENT_ERROR,
            *_AGENT_RUN_ERRORS,
        )
    )
    async def send_message(
        self, message: SendMessageParams, *, turns: Turns = inject()
    ) -> AsyncIterator[SessionStreamEvent]:
        events = await turns.send_message(
            session_id=message.session_id,
            user_id=self.current_user.id,
            content=message.content,
            model_id=message.model_id,
            attachments=to_session_message_attachments(message.attachments),
            image_attachments=to_session_image_attachment_references(
                message.image_attachments
            ),
        )
        return session_events(events)

    @_socket.stream()
    @contract(raises=(INVALID_SESSION_PHASE_TRANSITION_ERROR, *_AGENT_RUN_ERRORS))
    async def complete_onboarding(
        self,
        session_id: SessionId,
        model_id: str | None = None,
        *,
        turns: Turns = inject(),
    ) -> AsyncIterator[SessionStreamEvent]:
        events = await turns.complete_onboarding(
            session_id=session_id,
            user_id=self.current_user.id,
            model_id=model_id,
        )
        return session_events(events)

    @_socket.stream()
    @contract(raises=_RUNNING_TURN_ERRORS)
    async def watch_run(
        self, session_id: SessionId, run_id: UUID, *, turns: Turns = inject()
    ) -> AsyncIterator[SessionStreamEvent]:
        events = await turns.watch(
            session_id=session_id,
            user_id=self.current_user.id,
            run_id=run_id,
        )
        return session_events(events)

    @_socket.stream()
    @contract(
        raises=(
            SESSION_PLAYLIST_EMPTY_ERROR,
            SESSION_PLAYLIST_MISSING_SPOTIFY_TRACKS_ERROR,
            SESSION_EXPORT_REQUIRES_SPOTIFY_CONNECTION_ERROR,
        )
    )
    async def export_spotify(
        self, session_id: SessionId, *, exporter: SpotifyExport = inject()
    ) -> AsyncIterator[SpotifyExportEvent]:
        return await spotify_export_events(
            exporter, session_id=session_id, user_id=self.current_user.id
        )

    @_socket.method()
    @contract(idempotent=True)
    async def stop_run(self, session_id: SessionId, *, turns: Turns = inject()) -> None:
        await turns.control(
            session_id=session_id,
            user_id=self.current_user.id,
            command=RunCommand.STOP,
        )

    @_socket.method()
    async def pause_run(
        self, session_id: SessionId, *, turns: Turns = inject()
    ) -> None:
        await turns.control(
            session_id=session_id,
            user_id=self.current_user.id,
            command=RunCommand.PAUSE,
        )

    @_socket.method()
    async def resume_run(
        self, session_id: SessionId, *, turns: Turns = inject()
    ) -> None:
        await turns.control(
            session_id=session_id,
            user_id=self.current_user.id,
            command=RunCommand.RESUME,
        )
