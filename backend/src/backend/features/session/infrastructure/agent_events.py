from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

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
from harnessed import SessionStatus
from harnessed.events import Compaction, Session, Text, Tool
from harnessed.events.stream import TurnResultEvent
from harnessed.models import StopReason, TextPurpose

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

# Enough results to show what a tool found, without persisting unbounded lists.
_PREVIEW_LIMIT = 10


class AgentRunEventMapper:
    """Translates one run's agent events into ``Runner`` events.

    Create one per run: it collects result previews until their tool call
    finishes, remembers which calls the UI shows, and tracks the run status.
    """

    def __init__(self) -> None:
        self._announced: set[str] = set()
        self._previews: dict[str, list[ToolResultItem]] = {}
        self._status = RunStatus.RUNNING

    def map(self, event: AgentEvent) -> list[RunnerEvent]:
        match event:
            case Text.DeltaEvent(text_part=part) if (
                part and part.purpose is TextPurpose.PROGRESS
            ):
                return []
            case Text.DeltaEvent(text=text) if text:
                return [RunnerAssistantMessageChunk(chunk=text)]
            case AssistantRepliedEvent():
                return [RunnerAssistantMessage(content=event.text)]
            case ToolCallAnnouncedEvent():
                return self._announce(event)
            case Tool.CallFinishedEvent():
                return self._finish(event)
            case TracksFoundEvent() | PlaylistsFoundEvent():
                self._previews[event.call_id] = _previews(event)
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
            case Compaction.StartedEvent():
                return self._compaction_started()
            case Compaction.FinishedEvent():
                return self._compaction_finished(event)
            case Session.StatusChangedEvent():
                return self._status_changed(event.status)
            case TurnResultEvent():
                return _turn_ended(event)
        return []

    def _announce(self, event: ToolCallAnnouncedEvent) -> list[RunnerEvent]:
        call = event.call
        self._announced.add(call.id)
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
                        arguments=_plain_json(call.arguments),
                        status_label=event.status_label,
                        action_type=action_type,
                    ),
                )
            ),
        ]

    def _finish(self, event: Tool.CallFinishedEvent) -> list[RunnerEvent]:
        call_id = event.call.id
        items = self._previews.pop(call_id, [])
        # Calls the UI never showed, such as onboarding questions, end silently.
        if call_id not in self._announced:
            return []
        self._announced.discard(call_id)
        return [
            RunnerToolCallCompleted(
                tool_call_id=call_id, result=event.result.text, items=items
            )
        ]

    def _compaction_started(self) -> list[RunnerEvent]:
        return self._set_status(RunStatus.COMPACTING)

    def _compaction_finished(
        self, event: Compaction.FinishedEvent
    ) -> list[RunnerEvent]:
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


def _turn_ended(event: TurnResultEvent[Any]) -> list[RunnerEvent]:
    if event.result.stop_reason in (StopReason.ABORTED, StopReason.STOPPED):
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
    return items[:_PREVIEW_LIMIT]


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


def _plain_json(value: Any) -> Any:
    """Copy harnessed's frozen tool arguments into plain JSON containers."""
    if isinstance(value, Mapping):
        return {key: _plain_json(item) for key, item in value.items()}
    if isinstance(value, tuple | list):
        return [_plain_json(item) for item in value]
    return value
