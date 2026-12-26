from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from harnessed import SessionStatus
from harnessed.events import (
    CompactionFinishedEvent,
    CompactionStartedEvent,
    SessionStatusChangedEvent,
    TextDeltaEvent,
    ToolCallFinishedEvent,
    TurnOutcome,
)
from harnessed.events.stream import RunResultEvent
from harnessed.models import TextPurpose

from agent import (
    AgentEvent,
    AssistantRepliedEvent,
    Deck,
    DeckCreatedEvent,
    DeckTrack,
    DeckTracksAddedEvent,
    DeckTracksRemovedEvent,
    DeckTracksReplacedEvent,
    PlaylistsFoundEvent,
    QuestionAskedEvent,
    SpotifyRetryEvent,
    ToolCallAnnouncedEvent,
    TracksFoundEvent,
)
from backend.features.session.application import (
    RunnerAssistantMessage,
    RunnerAssistantMessageChunk,
    RunnerCancelled,
    RunnerContextCompacted,
    RunnerEvent,
    RunnerPlaylistTrackReplacement,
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
)
from backend.features.session.domain import (
    PendingCall,
    Playlist,
    PlaylistTrack,
    RunStatus,
    ToolActionType,
    ToolFunction,
    ToolResultItem,
)

_MAX_PERSISTED_PREVIEWS = 10


class AgentRunEventMapper:
    def __init__(self) -> None:
        self._call_ids_shown_in_ui: set[str] = set()
        self._previews_of_running_calls: dict[str, list[ToolResultItem]] = {}
        self._status = RunStatus.RUNNING

    def map(  # noqa: C901, PLR0911, PLR0912 -- one case per event
        self, event: AgentEvent
    ) -> list[RunnerEvent]:
        match event:
            case TextDeltaEvent(text_part=part) if (
                part and part.purpose is TextPurpose.PROGRESS
            ):
                return []
            case TextDeltaEvent(text=text) if text:
                return [RunnerAssistantMessageChunk(chunk=text)]
            case AssistantRepliedEvent():
                return [RunnerAssistantMessage(content=event.text)]
            case ToolCallAnnouncedEvent():
                return self._announce(event)
            case ToolCallFinishedEvent():
                return self._finish(event)
            case TracksFoundEvent() | PlaylistsFoundEvent():
                self._previews_of_running_calls[event.call_id] = _previews(event)
                return []
            case SpotifyRetryEvent():
                return [_retry(event)]
            case DeckCreatedEvent():
                return [RunnerPlaylistUpdated(playlist=_playlist(event.deck))]
            case (
                DeckTracksAddedEvent()
                | DeckTracksRemovedEvent()
                | DeckTracksReplacedEvent()
            ):
                return [_playlist_change(event)]
            case QuestionAskedEvent():
                return [_question(event)]
            case CompactionStartedEvent():
                return self._compaction_started()
            case CompactionFinishedEvent():
                return self._compaction_finished(event)
            case SessionStatusChangedEvent():
                return self._status_changed(event.status)
            case RunResultEvent():
                return _turn_ended(event)
        return []

    def _announce(self, event: ToolCallAnnouncedEvent) -> list[RunnerEvent]:
        call = event.call
        self._call_ids_shown_in_ui.add(call.id)
        action_type = (
            ToolActionType(event.action_type.value) if event.action_type else None
        )
        return [
            RunnerToolCallSequenceStarted(label=event.batch_label),
            RunnerToolCallStarted(
                call=PendingCall(
                    id=call.id,
                    function=ToolFunction(
                        name=call.name,
                        arguments=_thaw_frozen_json(call.arguments),
                        status_label=event.status_label,
                        action_type=action_type,
                    ),
                )
            ),
        ]

    def _finish(self, event: ToolCallFinishedEvent) -> list[RunnerEvent]:
        call_id = event.call.id
        items = self._previews_of_running_calls.pop(call_id, [])
        shown_in_ui = call_id in self._call_ids_shown_in_ui
        if not shown_in_ui:
            return []
        self._call_ids_shown_in_ui.discard(call_id)
        return [
            RunnerToolCallCompleted(
                tool_call_id=call_id, result=event.result.text, items=items
            )
        ]

    def _compaction_started(self) -> list[RunnerEvent]:
        return self._set_status(RunStatus.COMPACTING)

    def _compaction_finished(self, event: CompactionFinishedEvent) -> list[RunnerEvent]:
        events: list[RunnerEvent] = []
        if event.after_tokens is not None:
            events.append(
                RunnerContextCompacted(
                    tokens_before=event.before_tokens, tokens_after=event.after_tokens
                )
            )
        return [*events, *self._set_status(RunStatus.RUNNING)]

    def _status_changed(self, status: SessionStatus) -> list[RunnerEvent]:
        match status:
            case SessionStatus.PAUSED:
                return self._set_status(RunStatus.PAUSED)
            case SessionStatus.RUNNING:
                return self._set_status(RunStatus.RUNNING)
        return []

    def _set_status(self, status: RunStatus) -> list[RunnerEvent]:
        if status is self._status:
            return []
        self._status = status
        return [RunnerStatusChanged(status=status)]


def _turn_ended(event: RunResultEvent[Any]) -> list[RunnerEvent]:
    if event.result.outcome in (TurnOutcome.ABORTED, TurnOutcome.STOPPED):
        return [RunnerCancelled()]
    return []


def _previews(event: TracksFoundEvent | PlaylistsFoundEvent) -> list[ToolResultItem]:
    if isinstance(event, TracksFoundEvent):
        items = [
            ToolResultItem(
                title=track.title,
                cover_url=track.cover_url,
                artist=track.artist,
                track_uri=track.uri,
            )
            for track in event.tracks
        ]
    else:
        items = [
            ToolResultItem(title=playlist.name, cover_url=playlist.cover_url)
            for playlist in event.playlists
        ]
    return items[:_MAX_PERSISTED_PREVIEWS]


def _retry(event: SpotifyRetryEvent) -> RunnerToolCallRetry:
    return RunnerToolCallRetry(
        tool_call_id=event.call_id,
        name=event.tool_name,
        attempt=event.attempt,
        max_attempts=event.max_attempts,
        retry_in_seconds=event.retry_in_seconds,
    )


def _question(event: QuestionAskedEvent) -> RunnerEvent:
    if event.is_last_question:
        return RunnerSuspendedForInput(
            question=event.question,
            hint=event.hint,
            options=list(event.options),
            recommended_option=event.recommended_option,
            selection_mode=event.selection_mode,
            is_last_question=True,
        )
    return RunnerQuestionAsked(
        question=event.question,
        hint=event.hint,
        options=list(event.options),
        recommended_option=event.recommended_option,
        selection_mode=event.selection_mode,
    )


def _playlist_change(
    event: DeckTracksAddedEvent | DeckTracksRemovedEvent | DeckTracksReplacedEvent,
) -> RunnerEvent:
    playlist_id = UUID(event.deck_id)
    match event:
        case DeckTracksAddedEvent():
            tracks = [_playlist_track(track) for track in event.tracks]
            return RunnerPlaylistTracksAdded(playlist_id=playlist_id, tracks=tracks)
        case DeckTracksRemovedEvent():
            track_ids = [UUID(track_id) for track_id in event.track_ids]
            return RunnerPlaylistTracksRemoved(
                playlist_id=playlist_id, track_ids=track_ids
            )
        case DeckTracksReplacedEvent():
            replacements = [
                RunnerPlaylistTrackReplacement(
                    track_id=UUID(replacement.track_id),
                    track=_playlist_track(replacement.track),
                )
                for replacement in event.replacements
            ]
            return RunnerPlaylistTracksReplaced(
                playlist_id=playlist_id, replacements=replacements
            )


def _playlist(deck: Deck) -> Playlist:
    tracks = [_playlist_track(track) for track in deck.tracks]
    return Playlist.restore(
        id=UUID(deck.id), created_at=datetime.now(UTC), name=deck.name, tracks=tracks
    )


def _playlist_track(track: DeckTrack) -> PlaylistTrack:
    return PlaylistTrack.restore(
        id=UUID(track.id),
        created_at=datetime.now(UTC),
        title=track.title,
        artist=track.artist,
        year=track.year,
        spotify_uri=track.spotify_uri,
        cover_url=track.cover_url,
    )


def _thaw_frozen_json(value: Any) -> Any:
    match value:
        case Mapping():
            return {key: _thaw_frozen_json(item) for key, item in value.items()}
        case tuple() | list():
            return [_thaw_frozen_json(item) for item in value]
        case _:
            return value
