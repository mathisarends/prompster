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
    tokens_before: int
    tokens_after: int


@dataclass(frozen=True, slots=True)
class RunStatusChanged:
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
    options: tuple[str, ...] | None = None
    recommended_option: str | None = None
    selection_mode: OnboardingQuestionSelectionMode = (
        OnboardingQuestionSelectionMode.SINGLE_SELECT
    )
    question_id: UUID | None = None
    is_last_question: bool = False


type TransientEvent = ToolCallRetry | ContextCompacted | RunStatusChanged

type Event = (
    TransientEvent
    | Snapshot
    | AssistantMessageStarted
    | AssistantMessageChunk
    | AssistantMessageCompleted
    | AssistantMessageCancelled
    | ToolCallSequenceAdded
    | ToolCallResolved
    | ToolCallFailed
    | ToolCallSequenceCompleted
    | PlaylistSet
    | PlaylistTrackAdded
    | PlaylistTrackRemoved
    | PlaylistTrackReplaced
    | TitleGenerated
    | OnboardingQuestionAsked
    | SuspendedForInput
)
