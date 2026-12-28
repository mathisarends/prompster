import asyncio
import logging
from collections.abc import AsyncGenerator, Callable, Sequence
from contextlib import aclosing
from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from fastapi_canon import Scoped

from backend.features.session.application.access import get_authorized_session
from backend.features.session.application.attachments import (
    ALLOWED_IMAGE_CONTENT_TYPES,
    MAX_IMAGE_ATTACHMENT_SIZE_BYTES,
    MAX_IMAGE_ATTACHMENTS_PER_MESSAGE,
    ImageReference,
    InvalidImageAttachmentError,
    normalize_content_type,
)
from backend.features.session.application.events import (
    AssistantMessageCancelled,
    AssistantMessageChunk,
    AssistantMessageCompleted,
    AssistantMessageStarted,
    ContextCompacted,
    Event,
    OnboardingQuestionAsked,
    PlaylistSet,
    PlaylistTrackAdded,
    PlaylistTrackRemoved,
    PlaylistTrackReplaced,
    RunStatusChanged,
    Snapshot,
    SuspendedForInput,
    SuspensionKind,
    TitleGenerated,
    ToolCallResolved,
    ToolCallRetry,
    ToolCallSequenceAdded,
    ToolCallSequenceCompleted,
    TransientEvent,
)
from backend.features.session.application.ports import (
    MessageAttachmentStore,
    Runner,
    RunnerAssistantMessage,
    RunnerAssistantMessageChunk,
    RunnerCancelled,
    RunnerContextCompacted,
    RunnerEvent,
    RunnerPlaylistTracksAdded,
    RunnerPlaylistTracksRemoved,
    RunnerPlaylistTracksReplaced,
    RunnerPlaylistUpdated,
    RunnerQuestionAsked,
    RunnerStatusChanged,
    RunnerSuspendedForInput,
    RunnerToolCallCompleted,
    RunnerToolCallRetry,
    RunnerToolCallSequenceStarted,
    RunnerToolCallStarted,
    TitleGenerator,
)
from backend.features.session.application.runs import (
    ActiveRun,
    ActiveRuns,
    RunCommand,
)
from backend.features.session.domain import (
    AssistantMessage,
    ImageAttachment,
    NoPendingToolCallSequenceError,
    Playlist,
    Session,
    SessionRepository,
    ToolCallSequence,
    ToolResultItem,
    UserMessageAttachment,
    UserMessageAttachmentKind,
)

logger = logging.getLogger(__name__)

_FALLBACK_TITLE = "New Session"
_MAX_TITLE_LENGTH = 120


@dataclass(frozen=True, slots=True)
class MessageAttachment:
    kind: str
    external_id: str
    title: str
    subtitle: str | None = None
    image_url: str | None = None
    spotify_id: str | None = None


@dataclass(frozen=True, slots=True)
class _ResolvedToolCall:
    sequence_id: UUID
    tool_call_id: str
    result: str
    sequence_completed: bool
    items: tuple[ToolResultItem, ...] = field(default_factory=tuple)


# smelt: ignore-next[modeling/missing-dataclass-option] -- runner events update it
@dataclass(slots=True)
class _AgentRunState:
    current_assistant_message: AssistantMessage | None = None
    pending_tool_call_sequence_label: str | None = None
    skipped_onboarding_tool_call_ids: set[str] = field(default_factory=set)
    cancelled: bool = False
    stopped: bool = False


class Conversation:
    def __init__(
        self,
        sessions: Scoped[SessionRepository],
        runner: Runner,
        active_runs: ActiveRuns,
        message_attachment_store: MessageAttachmentStore,
        title_generator: TitleGenerator,
    ) -> None:
        self._sessions = sessions
        self._runner = runner
        self._active_runs = active_runs
        self._message_attachment_store = message_attachment_store
        self._title_generator = title_generator

    async def send_message(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        content: str,
        attachments: Sequence[MessageAttachment] = (),
        image_attachments: Sequence[ImageReference] = (),
        model_id: str | None = None,
    ) -> AsyncGenerator[Event]:
        await self._require_access(session_id=session_id, user_id=user_id)
        with self._active_runs.claim(session_id=session_id) as run:
            session = await self._load_session(session_id=session_id, user_id=user_id)
            deck_before = session.playlist_fingerprint
            referenced_images = await self._promote_image_attachment_references(
                user_id=user_id,
                session_id=session.id,
                image_attachments=image_attachments,
            )
            session.add_user_message(
                content=content,
                attachments=self._to_user_message_attachments(attachments),
                image_attachments=referenced_images,
            )
            title_task = self._maybe_start_title_generation(
                session=session,
                prompt=content,
            )
            async with aclosing(
                self._run_agent_and_generate_title(
                    session=session,
                    run=run,
                    title_task=title_task,
                    model_id=model_id,
                )
            ) as events:
                async for event in events:
                    yield event
            await self._save_turn(session=session, deck_before=deck_before)

    async def submit_onboarding_answer(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        question_id: UUID,
        answer: str | None = None,
        answers: list[str] | None = None,
    ) -> Session:
        async with self._sessions.open() as repository:
            session = await get_authorized_session(
                repository, session_id=session_id, user_id=user_id
            )
            session.answer_onboarding_question(
                question_id=question_id,
                answer=answer,
                answers=answers,
            )
            return await repository.save(session=session)

    async def complete_onboarding(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        model_id: str | None = None,
    ) -> AsyncGenerator[Event]:
        await self._require_access(session_id=session_id, user_id=user_id)
        with self._active_runs.claim(session_id=session_id) as run:
            session = await self._load_session(session_id=session_id, user_id=user_id)
            deck_before = session.playlist_fingerprint
            session.advance_to_building_phase()
            yield Snapshot(session=session)

            async with aclosing(
                self._run_agent_and_consume_user_curation_events(
                    session=session,
                    run=run,
                    model_id=model_id,
                )
            ) as events:
                async for event in events:
                    yield event
            await self._save_turn(session=session, deck_before=deck_before)

    async def control_run(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        command: RunCommand,
    ) -> bool:
        await self._require_access(session_id=session_id, user_id=user_id)
        return self._active_runs.send_if_running(session_id=session_id, command=command)

    async def _require_access(self, *, session_id: UUID, user_id: UUID) -> None:
        await self._load_session(session_id=session_id, user_id=user_id)

    async def _load_session(self, *, session_id: UUID, user_id: UUID) -> Session:
        async with self._sessions.open() as repository:
            return await get_authorized_session(
                repository, session_id=session_id, user_id=user_id
            )

    async def _save_turn(self, *, session: Session, deck_before: str | None) -> None:
        async with self._sessions.open() as repository:
            stored = await repository.get_by_id(session_id=session.id)
            session.adopt_edits_made_during_turn(stored, deck_before=deck_before)
            await repository.save(session=session)

    def _maybe_start_title_generation(
        self,
        *,
        session: Session,
        prompt: str,
    ) -> asyncio.Task[str] | None:
        if session.title.strip():
            return None

        return asyncio.create_task(
            self._title_generator.generate(initial_prompt=prompt)
        )

    async def _run_agent_and_generate_title(
        self,
        *,
        session: Session,
        run: ActiveRun,
        title_task: asyncio.Task[str] | None = None,
        model_id: str | None = None,
    ) -> AsyncGenerator[Event]:
        try:
            async with aclosing(
                self._run_agent_and_consume_user_curation_events(
                    session=session,
                    run=run,
                    model_id=model_id,
                )
            ) as events:
                async for event in events:
                    yield event
                    for title_event in self._emit_title_if_ready(
                        session=session,
                        title_task=title_task,
                    ):
                        yield title_event
            for title_event in await self._flush_title(
                session=session,
                title_task=title_task,
            ):
                yield title_event
        finally:
            if title_task is not None and not title_task.done():
                title_task.cancel()
                await asyncio.gather(title_task, return_exceptions=True)
            elif title_task is not None and title_task.done():
                self._mark_title_error_as_handled(title_task)

    def _emit_title_if_ready(
        self,
        *,
        session: Session,
        title_task: asyncio.Task[str] | None,
    ) -> tuple[Event, ...]:
        if title_task is None or not title_task.done() or session.title.strip():
            return ()

        return self._apply_title(
            session=session,
            raw_title=self._title_or_fallback(title_task),
        )

    async def _flush_title(
        self,
        *,
        session: Session,
        title_task: asyncio.Task[str] | None,
    ) -> tuple[Event, ...]:
        if title_task is None or session.title.strip():
            return ()

        try:
            raw_title = await title_task
        except asyncio.CancelledError:
            return ()
        except Exception:
            logger.exception("Session title generation failed, using the fallback")
            raw_title = _FALLBACK_TITLE

        return self._apply_title(session=session, raw_title=raw_title)

    def _apply_title(
        self,
        *,
        session: Session,
        raw_title: str,
    ) -> tuple[Event, ...]:
        title = (raw_title.strip() or _FALLBACK_TITLE)[:_MAX_TITLE_LENGTH]
        session.title = title
        return (TitleGenerated(title=title),)

    def _title_or_fallback(self, title_task: asyncio.Task[str]) -> str:
        try:
            return title_task.result()
        except asyncio.CancelledError:
            return _FALLBACK_TITLE
        except Exception:
            logger.exception("Session title generation failed, using the fallback")
            return _FALLBACK_TITLE

    def _mark_title_error_as_handled(self, title_task: asyncio.Task[str]) -> None:
        if not title_task.cancelled():
            title_task.exception()

    def _to_user_message_attachments(
        self,
        attachments: Sequence[MessageAttachment],
    ) -> list[UserMessageAttachment]:
        return [
            UserMessageAttachment(
                kind=UserMessageAttachmentKind(attachment.kind),
                external_id=attachment.external_id,
                title=attachment.title,
                subtitle=attachment.subtitle,
                image_url=attachment.image_url,
                spotify_id=attachment.spotify_id,
            )
            for attachment in attachments
        ]

    async def _promote_image_attachment_references(
        self,
        *,
        user_id: UUID,
        session_id: UUID,
        image_attachments: Sequence[ImageReference],
    ) -> list[ImageAttachment]:
        await self._validate_image_attachment_references(
            user_id=user_id,
            image_attachments=image_attachments,
        )
        created_at = datetime.now(UTC)
        promoted: list[ImageAttachment] = []
        for image in image_attachments:
            storage_key = (
                await self._message_attachment_store.promote_stashed_image_attachment(
                    user_id=user_id,
                    session_id=session_id,
                    stash_storage_key=image.storage_key,
                )
            )
            promoted.append(
                ImageAttachment.restore(
                    id=image.id,
                    created_at=created_at,
                    storage_key=storage_key,
                    content_type=normalize_content_type(image.content_type),
                    file_name=image.file_name,
                    size_bytes=image.size_bytes,
                )
            )
        return promoted

    async def _validate_image_attachment_references(
        self,
        *,
        user_id: UUID,
        image_attachments: Sequence[ImageReference],
    ) -> None:
        if len(image_attachments) > MAX_IMAGE_ATTACHMENTS_PER_MESSAGE:
            raise InvalidImageAttachmentError(
                f"A maximum of {MAX_IMAGE_ATTACHMENTS_PER_MESSAGE} images is "
                "allowed per message."
            )

        seen_ids: set[UUID] = set()
        seen_storage_keys: set[str] = set()
        prefix = f"users/{user_id}/stash/"
        for image in image_attachments:
            if image.id in seen_ids or image.storage_key in seen_storage_keys:
                raise InvalidImageAttachmentError(
                    "Duplicate image attachments are not allowed."
                )
            seen_ids.add(image.id)
            seen_storage_keys.add(image.storage_key)

            content_type = normalize_content_type(image.content_type)
            if content_type not in ALLOWED_IMAGE_CONTENT_TYPES:
                raise InvalidImageAttachmentError(
                    f"Unsupported image content type: {content_type}."
                )
            if image.size_bytes <= 0:
                raise InvalidImageAttachmentError(
                    f"Image '{image.file_name}' is empty."
                )
            if image.size_bytes > MAX_IMAGE_ATTACHMENT_SIZE_BYTES:
                raise InvalidImageAttachmentError(
                    f"Image '{image.file_name}' exceeds the maximum allowed size of "
                    f"{MAX_IMAGE_ATTACHMENT_SIZE_BYTES // (1024 * 1024)} MB."
                )
            if not image.storage_key.startswith(prefix):
                raise InvalidImageAttachmentError(
                    "Image attachment does not belong to this user."
                )
            if f"/{image.id}." not in image.storage_key:
                raise InvalidImageAttachmentError(
                    "Image attachment id does not match its storage key."
                )
            if not await self._message_attachment_store.exists(
                storage_key=image.storage_key,
            ):
                raise InvalidImageAttachmentError("Image attachment was not found.")

    async def _run_agent_and_consume_user_curation_events(
        self,
        *,
        session: Session,
        run: ActiveRun,
        model_id: str | None = None,
    ) -> AsyncGenerator[Event]:
        cancelled = False

        def _mark_cancelled() -> None:
            nonlocal cancelled
            cancelled = True

        async with aclosing(
            self._run_agent(
                session=session,
                run=run,
                model_id=model_id,
                on_cancelled=_mark_cancelled,
            )
        ) as events:
            async for event in events:
                yield event

        if cancelled:
            return

        events = session.unconsumed_user_curation_events
        if not events:
            return

        for event in events:
            event.mark_consumed()

    async def _run_agent(
        self,
        *,
        session: Session,
        run: ActiveRun,
        model_id: str | None = None,
        on_cancelled: Callable[[], None] | None = None,
    ) -> AsyncGenerator[Event]:
        state = _AgentRunState()

        async with aclosing(
            self._runner.run(session=session, run=run, model_id=model_id)
        ) as events:
            async for event in events:
                if not isinstance(event, RunnerAssistantMessageChunk):
                    logger.debug(
                        "Runner event received for session %s: %s",
                        session.id,
                        type(event).__name__,
                    )
                session_events = self._handle_runner_event(
                    event=event,
                    session=session,
                    state=state,
                )

                if state.cancelled and on_cancelled is not None:
                    on_cancelled()

                for session_event in session_events:
                    if not isinstance(session_event, AssistantMessageChunk):
                        logger.debug(
                            "Session event emitted for session %s: %s",
                            session.id,
                            type(session_event).__name__,
                        )
                    yield session_event

                if state.stopped:
                    return

    def _handle_runner_event(  # noqa: C901, PLR0911, PLR0912 -- one case per event
        self,
        *,
        event: RunnerEvent,
        session: Session,
        state: _AgentRunState,
    ) -> tuple[Event, ...]:
        match event:
            case RunnerAssistantMessageChunk():
                return self._handle_assistant_message_chunk(
                    event=event,
                    session=session,
                    state=state,
                )
            case RunnerAssistantMessage():
                return self._handle_assistant_message(
                    event=event,
                    session=session,
                    state=state,
                )
            case RunnerToolCallSequenceStarted():
                return self._handle_tool_call_sequence_started(
                    event=event,
                    state=state,
                )
            case RunnerToolCallStarted():
                return self._handle_tool_call_started(
                    event=event,
                    session=session,
                    state=state,
                )
            case RunnerToolCallCompleted():
                return self._handle_tool_call_completed(
                    event=event,
                    session=session,
                    state=state,
                )
            case RunnerToolCallRetry():
                return self._handle_tool_call_retry(
                    event=event,
                    session=session,
                )
            case RunnerContextCompacted():
                return (
                    ContextCompacted(
                        tokens_before=event.tokens_before,
                        tokens_after=event.tokens_after,
                    ),
                )
            case RunnerStatusChanged():
                return (RunStatusChanged(status=event.status),)
            case RunnerPlaylistUpdated():
                return self._handle_playlist_updated(
                    event=event,
                    session=session,
                )
            case RunnerPlaylistTracksAdded():
                return self._handle_playlist_tracks_added(
                    event=event,
                    session=session,
                )
            case RunnerPlaylistTracksRemoved():
                return self._handle_playlist_tracks_removed(
                    event=event,
                    session=session,
                )
            case RunnerPlaylistTracksReplaced():
                return self._handle_playlist_tracks_replaced(
                    event=event,
                    session=session,
                )
            case RunnerCancelled():
                return self._handle_runner_cancelled(
                    session=session,
                    state=state,
                )
            case RunnerQuestionAsked():
                return self._handle_question_asked(
                    event=event,
                    session=session,
                )
            case RunnerSuspendedForInput():
                return self._handle_suspended_for_input(
                    event=event,
                    session=session,
                    state=state,
                )
        raise TypeError(f"Unsupported runner event: {event!r}")

    def _handle_tool_call_completed(
        self,
        *,
        event: RunnerToolCallCompleted,
        session: Session,
        state: _AgentRunState,
    ) -> tuple[Event, ...]:
        if event.tool_call_id in state.skipped_onboarding_tool_call_ids:
            state.skipped_onboarding_tool_call_ids.remove(event.tool_call_id)
            return ()

        sequence = self._require_pending_tool_call_sequence(session=session)
        session.resolve_tool_call(
            tool_call_id=event.tool_call_id,
            result=event.result,
            items=event.items,
        )
        return self._to_tool_call_resolution_events(
            _ResolvedToolCall(
                sequence_id=sequence.id,
                tool_call_id=event.tool_call_id,
                result=event.result,
                sequence_completed=sequence.is_complete,
                items=tuple(event.items),
            )
        )

    def _require_pending_tool_call_sequence(
        self, *, session: Session
    ) -> ToolCallSequence:
        sequence = session.pending_tool_call_sequence()
        if sequence is None or not sequence.pending_calls:
            raise NoPendingToolCallSequenceError(
                f"Session {session.id} has no pending tool call sequence."
            )
        return sequence

    def _to_tool_call_resolution_events(
        self,
        resolved_tool_call: _ResolvedToolCall | None,
    ) -> tuple[Event, ...]:
        if resolved_tool_call is None:
            return ()
        events: list[Event] = [
            ToolCallResolved(
                sequence_id=resolved_tool_call.sequence_id,
                tool_call_id=resolved_tool_call.tool_call_id,
                result=resolved_tool_call.result,
                items=resolved_tool_call.items,
            )
        ]
        if resolved_tool_call.sequence_completed:
            events.append(
                ToolCallSequenceCompleted(sequence_id=resolved_tool_call.sequence_id)
            )
        return tuple(events)

    def _handle_assistant_message_chunk(
        self,
        *,
        event: RunnerAssistantMessageChunk,
        session: Session,
        state: _AgentRunState,
    ) -> tuple[Event, ...]:
        started_events = self._ensure_assistant_message_started(
            session=session,
            state=state,
        )
        events = list(started_events)
        message = self._require_current_run_assistant_message(state=state)

        session.append_to_current_assistant_message(event.chunk)
        events.append(
            AssistantMessageChunk(
                message_id=message.id,
                chunk=event.chunk,
            )
        )
        return tuple(events)

    def _handle_assistant_message(
        self,
        *,
        event: RunnerAssistantMessage,
        session: Session,
        state: _AgentRunState,
    ) -> tuple[Event, ...]:
        started_events = self._ensure_assistant_message_started(
            session=session,
            state=state,
        )
        events = list(started_events)
        message = self._require_current_run_assistant_message(state=state)

        if event.content and message.content:
            message.content = event.content
        elif event.content:
            session.append_to_current_assistant_message(event.content)
            events.append(
                AssistantMessageChunk(
                    message_id=message.id,
                    chunk=event.content,
                )
            )

        events.append(AssistantMessageCompleted(message=message))
        state.current_assistant_message = None
        return tuple(events)

    def _handle_tool_call_sequence_started(
        self,
        *,
        event: RunnerToolCallSequenceStarted,
        state: _AgentRunState,
    ) -> tuple[Event, ...]:
        state.pending_tool_call_sequence_label = event.label
        return ()

    def _handle_tool_call_started(
        self,
        *,
        event: RunnerToolCallStarted,
        session: Session,
        state: _AgentRunState,
    ) -> tuple[Event, ...]:
        finished_events = self._finish_current_assistant_message(state=state)
        events = list(finished_events)
        if event.call.function.is_onboarding_question:
            state.skipped_onboarding_tool_call_ids.add(event.call.id)
            state.pending_tool_call_sequence_label = None
            return tuple(events)

        sequence = session.add_tool_call(
            event.call,
            sequence_label=state.pending_tool_call_sequence_label,
        )
        state.pending_tool_call_sequence_label = None
        events.append(ToolCallSequenceAdded(sequence=sequence))
        return tuple(events)

    def _handle_tool_call_retry(
        self,
        *,
        event: RunnerToolCallRetry,
        session: Session,
    ) -> tuple[TransientEvent, ...]:
        pending_sequence = session.pending_tool_call_sequence()
        return (
            ToolCallRetry(
                tool_call_id=event.tool_call_id,
                name=event.name,
                attempt=event.attempt,
                max_attempts=event.max_attempts,
                retry_in_seconds=event.retry_in_seconds,
                sequence_id=pending_sequence.id if pending_sequence else None,
            ),
        )

    def _handle_playlist_updated(
        self,
        *,
        event: RunnerPlaylistUpdated,
        session: Session,
    ) -> tuple[Event, ...]:
        playlist = session.set_playlist(event.playlist)
        return (PlaylistSet(playlist=playlist),)

    def _handle_playlist_tracks_added(
        self,
        *,
        event: RunnerPlaylistTracksAdded,
        session: Session,
    ) -> tuple[Event, ...]:
        had_playlist = session.playlist is not None
        if had_playlist:
            playlist = session.add_tracks(list(event.tracks))
        else:
            playlist = session.set_playlist(
                Playlist.restore(
                    id=event.playlist_id,
                    created_at=datetime.now(UTC),
                    tracks=list(event.tracks),
                )
            )

        if not had_playlist:
            return (PlaylistSet(playlist=playlist),)

        return tuple(
            PlaylistTrackAdded(
                playlist_id=playlist.id,
                track=track,
            )
            for track in event.tracks
        )

    def _handle_playlist_tracks_removed(
        self,
        *,
        event: RunnerPlaylistTracksRemoved,
        session: Session,
    ) -> tuple[Event, ...]:
        playlist = session.playlist
        for track_id in event.track_ids:
            session.remove_track(
                track_id=track_id,
                record_user_curation_event=False,
            )
        if playlist is None:
            playlist = session.playlist

        if playlist is None:
            return ()

        return tuple(
            PlaylistTrackRemoved(
                playlist_id=playlist.id,
                track_id=track_id,
            )
            for track_id in event.track_ids
        )

    def _handle_playlist_tracks_replaced(
        self,
        *,
        event: RunnerPlaylistTracksReplaced,
        session: Session,
    ) -> tuple[Event, ...]:
        playlist = session.playlist
        for replacement in event.replacements:
            playlist = session.replace_track(
                track_id=replacement.track_id,
                track=replacement.track,
            )

        if playlist is None:
            return ()

        return tuple(
            PlaylistTrackReplaced(
                playlist_id=playlist.id,
                track_id=replacement.track_id,
                track=replacement.track,
            )
            for replacement in event.replacements
        )

    def _handle_runner_cancelled(
        self,
        *,
        session: Session,
        state: _AgentRunState,
    ) -> tuple[Event, ...]:
        state.cancelled = True
        state.stopped = True
        self._remove_parallel_pending_tool_calls(session)

        message = state.current_assistant_message
        state.current_assistant_message = None
        if message is None:
            return ()

        return (AssistantMessageCancelled(message_id=message.id),)

    def _remove_parallel_pending_tool_calls(self, session: Session) -> None:
        while session.remove_last_pending_tool_call() is not None:
            pass

    def _handle_question_asked(
        self,
        *,
        event: RunnerQuestionAsked,
        session: Session,
    ) -> tuple[Event, ...]:
        if event.question is None:
            return ()

        question = session.add_onboarding_question(
            question_text=event.question,
            hint=event.hint,
            options=tuple(event.options or []),
            recommended_option=event.recommended_option,
            selection_mode=event.selection_mode,
        )
        return (
            OnboardingQuestionAsked(
                question=question.question_text,
                options=tuple(question.options),
                hint=question.hint,
                recommended_option=question.recommended_option,
                selection_mode=question.selection_mode,
                question_id=question.id,
                is_last_question=question.is_last_question,
            ),
        )

    def _handle_suspended_for_input(
        self,
        *,
        event: RunnerSuspendedForInput,
        session: Session,
        state: _AgentRunState,
    ) -> tuple[Event, ...]:
        finished_events = self._finish_current_assistant_message(state=state)
        events = list(finished_events)
        question_id = None
        suspended_options = tuple(event.options or [])
        recommended_option = event.recommended_option
        if event.question is not None:
            question = session.add_onboarding_question(
                question_text=event.question,
                hint=event.hint,
                options=tuple(event.options or []),
                recommended_option=event.recommended_option,
                selection_mode=event.selection_mode,
                is_last_question=event.is_last_question,
            )
            question_id = question.id
            suspended_options = question.options
            recommended_option = question.recommended_option
        events.append(
            SuspendedForInput(
                kind=SuspensionKind.ONBOARDING_QUESTION,
                question=event.question,
                hint=event.hint,
                options=suspended_options,
                recommended_option=recommended_option,
                selection_mode=event.selection_mode,
                question_id=question_id,
                is_last_question=event.is_last_question,
            )
        )
        return tuple(events)

    def _ensure_assistant_message_started(
        self,
        *,
        session: Session,
        state: _AgentRunState,
    ) -> tuple[Event, ...]:
        if state.current_assistant_message is not None:
            return ()

        message = session.add_assistant_message()
        state.current_assistant_message = message
        return (AssistantMessageStarted(message=message),)

    def _finish_current_assistant_message(
        self,
        *,
        state: _AgentRunState,
    ) -> tuple[Event, ...]:
        message = state.current_assistant_message
        if message is None:
            return ()

        state.current_assistant_message = None
        return (AssistantMessageCompleted(message=message),)

    def _require_current_run_assistant_message(
        self,
        *,
        state: _AgentRunState,
    ) -> AssistantMessage:
        if state.current_assistant_message is None:
            raise RuntimeError("Runner event did not start an assistant message.")
        return state.current_assistant_message
