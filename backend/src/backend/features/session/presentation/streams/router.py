from collections.abc import AsyncIterator
from contextlib import aclosing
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

_SOCKET = "/api/v1/sessions/rpc"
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
    requires=Authentication.socket_user,
    raises=[SESSION_NOT_FOUND_ERROR, SESSION_ACCESS_DENIED_ERROR],
):
    current_user = inject(AuthenticatedUser)

    @ws.stream(_SOCKET)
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
        events = turns.send_message(
            session_id=message.session_id,
            user_id=self.current_user.id,
            content=message.content,
            model_id=message.model_id,
            attachments=to_session_message_attachments(message.attachments),
            image_attachments=to_session_image_attachment_references(
                message.image_attachments
            ),
        )
        async with aclosing(session_events(events)) as updates:
            async for event in updates:
                yield event

    @ws.stream(_SOCKET)
    @contract(raises=(INVALID_SESSION_PHASE_TRANSITION_ERROR, *_AGENT_RUN_ERRORS))
    async def complete_onboarding(
        self,
        session_id: SessionId,
        model_id: str | None = None,
        *,
        turns: Turns = inject(),
    ) -> AsyncIterator[SessionStreamEvent]:
        events = turns.complete_onboarding(
            session_id=session_id,
            user_id=self.current_user.id,
            model_id=model_id,
        )
        async with aclosing(session_events(events)) as updates:
            async for event in updates:
                yield event

    @ws.stream(_SOCKET)
    @contract(raises=_RUNNING_TURN_ERRORS)
    async def watch_run(
        self, session_id: SessionId, run_id: UUID, *, turns: Turns = inject()
    ) -> AsyncIterator[SessionStreamEvent]:
        events = turns.watch(
            session_id=session_id,
            user_id=self.current_user.id,
            run_id=run_id,
        )
        async with aclosing(session_events(events)) as updates:
            async for event in updates:
                yield event

    @ws.stream(_SOCKET)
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
        events = spotify_export_events(
            exporter, session_id=session_id, user_id=self.current_user.id
        )
        async with aclosing(events):
            async for event in events:
                yield event

    @ws.method(_SOCKET)
    @contract(idempotent=True)
    async def stop_run(self, session_id: SessionId, *, turns: Turns = inject()) -> None:
        await turns.control(
            session_id=session_id,
            user_id=self.current_user.id,
            command=RunCommand.STOP,
        )

    @ws.method(_SOCKET)
    async def pause_run(
        self, session_id: SessionId, *, turns: Turns = inject()
    ) -> None:
        await turns.control(
            session_id=session_id,
            user_id=self.current_user.id,
            command=RunCommand.PAUSE,
        )

    @ws.method(_SOCKET)
    async def resume_run(
        self, session_id: SessionId, *, turns: Turns = inject()
    ) -> None:
        await turns.control(
            session_id=session_id,
            user_id=self.current_user.id,
            command=RunCommand.RESUME,
        )
