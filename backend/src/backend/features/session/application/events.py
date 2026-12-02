from dataclasses import dataclass, field
from enum import StrEnum
from uuid import UUID

from backend.features.session.domain import (
    AssistantMessage,
    OnboardingQuestionSelectionMode,
    Playlist,
    PlaylistTrack,
    RunStatus,
    Session,
    ToolCallSequence,
    ToolResultItem,
)


class SuspensionKind(StrEnum):
    ONBOARDING_QUESTION = "onboarding_question"
    PLAYLIST_CONTEXT = "playlist_context"


@dataclass(frozen=True, slots=True)
class Snapshot:
    session: Session


@dataclass(frozen=True, slots=True)
class AssistantMessageStarted:
    message: AssistantMessage


@dataclass(frozen=True, slots=True)
class AssistantMessageChunk:
    message_id: UUID
    chunk: str


@dataclass(frozen=True, slots=True)
class AssistantMessageCompleted:
    message: AssistantMessage


@dataclass(frozen=True, slots=True)
class AssistantMessageCancelled:
    message_id: UUID


@dataclass(frozen=True, slots=True)
class ToolCallSequenceAdded:
    sequence: ToolCallSequence


@dataclass(frozen=True, slots=True)
class ToolCallResolved:
    sequence_id: UUID
    tool_call_id: str
    result: str
    items: tuple[ToolResultItem, ...] = field(default_factory=tuple)


@dataclass(frozen=True, slots=True)
class ToolCallFailed:
    sequence_id: UUID
    tool_call_id: str
    error: str


@dataclass(frozen=True, slots=True)
class ToolCallRetry:
    """A transient retry of a still-pending tool call's upstream request.

    Surfaced live for reassurance; never persisted and does not mutate the
    session. ``sequence_id`` is best-effort — it is ``None`` if no pending
    sequence is found (e.g. for skipped onboarding-question tool calls).
    """

    tool_call_id: str
    name: str
    attempt: int
    max_attempts: int
    retry_in_seconds: float | None = None
    sequence_id: UUID | None = None


@dataclass(frozen=True, slots=True)
class ToolCallSequenceCompleted:
    sequence_id: UUID


@dataclass(frozen=True, slots=True)
class PlaylistSet:
    playlist: Playlist


@dataclass(frozen=True, slots=True)
class PlaylistTrackAdded:
    playlist_id: UUID
    track: PlaylistTrack


@dataclass(frozen=True, slots=True)
class PlaylistTrackRemoved:
    playlist_id: UUID
    track_id: UUID


@dataclass(frozen=True, slots=True)
class PlaylistTrackReplaced:
    playlist_id: UUID
    track_id: UUID
    track: PlaylistTrack


@dataclass(frozen=True, slots=True)
class ContextCompacted:
    """The agent summarized older history to stay inside the context window.

    Transient and informational: never persisted, never mutates the session.
    """

    tokens_before: int
    tokens_after: int


@dataclass(frozen=True, slots=True)
class RunStatusChanged:
    """The running turn paused, resumed or is compacting its context."""

    status: RunStatus


@dataclass(frozen=True, slots=True)
class TitleGenerated:
    title: str


@dataclass(frozen=True, slots=True)
class OnboardingQuestionAsked:
    question: str
    options: tuple[str, ...]
    hint: str | None = None
    recommended_option: str | None = None
    selection_mode: OnboardingQuestionSelectionMode = (
        OnboardingQuestionSelectionMode.SINGLE_SELECT
    )
    question_id: UUID | None = None
    is_last_question: bool = False


@dataclass(frozen=True, slots=True)
class SuspendedForInput:
    kind: SuspensionKind
    question: str | None = None
    hint: str | None = None
    options: list[str] | None = None
    recommended_option: str | None = None
    selection_mode: OnboardingQuestionSelectionMode = (
        OnboardingQuestionSelectionMode.SINGLE_SELECT
    )
    question_id: UUID | None = None
    is_last_question: bool = False


type Event = (
    Snapshot
    | AssistantMessageStarted
    | AssistantMessageChunk
    | AssistantMessageCompleted
    | AssistantMessageCancelled
    | ToolCallSequenceAdded
    | ToolCallResolved
    | ToolCallFailed
    | ToolCallRetry
    | ToolCallSequenceCompleted
    | PlaylistSet
    | PlaylistTrackAdded
    | PlaylistTrackRemoved
    | PlaylistTrackReplaced
    | TitleGenerated
    | ContextCompacted
    | RunStatusChanged
    | OnboardingQuestionAsked
    | SuspendedForInput
)
