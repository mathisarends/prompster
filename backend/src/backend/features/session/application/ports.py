from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from backend.features.session.domain import (
    OnboardingQuestionSelectionMode,
    PendingCall,
    Playlist,
    PlaylistTrack,
    RunStatus,
    Session,
    ToolResultItem,
)


@dataclass(frozen=True, slots=True)
class StoredAttachment:
    storage_key: str
    content_type: str
    file_name: str
    size_bytes: int


class MessageAttachmentStore(ABC):
    @abstractmethod
    async def save_stashed_image_attachment(
        self,
        *,
        user_id: UUID,
        attachment_id: UUID,
        file_name: str,
        content_type: str,
        content: bytes,
    ) -> StoredAttachment:
        """Persist a loose, not-yet-referenced image upload in the user's stash."""

    @abstractmethod
    async def promote_stashed_image_attachment(
        self,
        *,
        user_id: UUID,
        session_id: UUID,
        stash_storage_key: str,
    ) -> str:
        """Move a stashed image into the chat folder and return its new key."""

    @abstractmethod
    async def exists(self, *, storage_key: str) -> bool:
        pass

    @abstractmethod
    async def load_bytes(self, *, storage_key: str) -> bytes:
        pass

    @abstractmethod
    async def create_signed_url(
        self,
        *,
        storage_key: str,
        expires_in_seconds: int,
    ) -> str:
        pass

    @abstractmethod
    async def delete_session_attachments(
        self,
        *,
        user_id: UUID,
        session_id: UUID,
    ) -> None:
        pass

    @abstractmethod
    async def delete_user_attachments(self, *, user_id: UUID) -> None:
        pass


@dataclass(frozen=True, slots=True)
class Summary:
    id: UUID
    title: str
    is_starred: bool
    created_at: datetime
    last_activity_at: datetime
    cover_urls: tuple[str, ...] = ()


class SummaryQuery(ABC):
    @abstractmethod
    async def list_for_owner(
        self,
        *,
        owner_id: UUID,
        limit: int,
        offset: int,
    ) -> list[Summary]: ...

    @abstractmethod
    async def search_for_owner(
        self,
        *,
        owner_id: UUID,
        query: str,
        limit: int,
        offset: int,
    ) -> list[Summary]: ...


class TitleGenerator(ABC):
    @abstractmethod
    async def generate(self, initial_prompt: str) -> str:
        """Generates a short title based on the initial prompt."""


@dataclass(frozen=True, slots=True)
class PlaylistDeckTrack:
    title: str
    artist_names: str
    release_year: int | None
    spotify_url: str
    cover_url: str | None = None


class PlaylistDeckGenerator(ABC):
    @abstractmethod
    async def generate(
        self,
        tracks: list[PlaylistDeckTrack],
        *,
        page_limit: int | None = None,
    ) -> bytes:
        """Generates a playlist deck document from tracks."""


@dataclass(frozen=True, slots=True)
class PlaylistMetadataTrack:
    title: str
    artist: str
    year: int


@dataclass(frozen=True, slots=True)
class PlaylistMetadata:
    name: str
    description: str


class PlaylistMetadataGenerator(ABC):
    @abstractmethod
    async def generate(self, tracks: list[PlaylistMetadataTrack]) -> PlaylistMetadata:
        """Generates a meaningful playlist name and description from the tracks."""


class RunStore(ABC):
    @abstractmethod
    async def register(self, *, session_id: UUID, run_id: UUID) -> None:
        """Registers the currently active run for a session."""

    @abstractmethod
    async def complete(self, *, session_id: UUID, run_id: UUID) -> None:
        """Removes the active run if it still matches the given run id."""

    @abstractmethod
    async def request_stop(self, *, session_id: UUID) -> bool:
        """Persists a stop request for the active session run."""

    @abstractmethod
    async def is_stop_requested(self, *, session_id: UUID, run_id: UUID) -> bool:
        """Returns whether the active run has a persisted stop request."""


class _RunnerEvent(BaseModel):
    # ``frozen`` keeps the value-object semantics of the previous frozen
    # dataclasses; ``arbitrary_types_allowed`` lets the events carry plain
    # domain objects (Entity-based ``Playlist``/``PlaylistTrack``) as-is
    # without pydantic trying to validate or coerce them.
    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)


class RunnerAssistantMessage(_RunnerEvent):
    content: str


class RunnerAssistantMessageChunk(_RunnerEvent):
    chunk: str


class RunnerToolCallStarted(_RunnerEvent):
    call: PendingCall


class RunnerToolCallSequenceStarted(_RunnerEvent):
    label: str | None = None


class RunnerToolCallCompleted(_RunnerEvent):
    tool_call_id: str
    result: str
    items: list[ToolResultItem] = Field(default_factory=list)


class RunnerToolCallRetry(_RunnerEvent):
    tool_call_id: str
    name: str
    attempt: int
    max_attempts: int
    retry_in_seconds: float | None = None


class RunnerPlaylistUpdated(_RunnerEvent):
    playlist: Playlist


class RunnerPlaylistTracksAdded(_RunnerEvent):
    playlist_id: UUID
    tracks: list[PlaylistTrack]


class RunnerPlaylistTracksRemoved(_RunnerEvent):
    playlist_id: UUID
    track_ids: list[UUID]


class RunnerPlaylistTrackReplacement(_RunnerEvent):
    track_id: UUID
    track: PlaylistTrack


class RunnerPlaylistTracksReplaced(_RunnerEvent):
    playlist_id: UUID
    replacements: list[RunnerPlaylistTrackReplacement]


class RunnerContextCompacted(_RunnerEvent):
    tokens_before: int
    tokens_after: int


class RunnerStatusChanged(_RunnerEvent):
    status: RunStatus


class RunnerCancelled(_RunnerEvent):
    pass


class RunnerQuestionAsked(_RunnerEvent):
    question: str | None = None
    hint: str | None = None
    options: list[str] | None = None
    recommended_option: str | None = None
    selection_mode: OnboardingQuestionSelectionMode = (
        OnboardingQuestionSelectionMode.SINGLE_SELECT
    )


class RunnerSuspendedForInput(_RunnerEvent):
    question: str | None = None
    hint: str | None = None
    options: list[str] | None = None
    recommended_option: str | None = None
    selection_mode: OnboardingQuestionSelectionMode = (
        OnboardingQuestionSelectionMode.SINGLE_SELECT
    )
    is_last_question: bool = False


type RunnerEvent = (
    RunnerAssistantMessage
    | RunnerAssistantMessageChunk
    | RunnerToolCallSequenceStarted
    | RunnerToolCallStarted
    | RunnerToolCallCompleted
    | RunnerToolCallRetry
    | RunnerPlaylistUpdated
    | RunnerPlaylistTracksAdded
    | RunnerPlaylistTracksRemoved
    | RunnerPlaylistTracksReplaced
    | RunnerContextCompacted
    | RunnerStatusChanged
    | RunnerCancelled
    | RunnerQuestionAsked
    | RunnerSuspendedForInput
)


class Runner(ABC):
    @abstractmethod
    def run(
        self,
        *,
        session: Session,
        model_id: str | None = None,
    ) -> AsyncGenerator[RunnerEvent]:
        """Runs the agent with the session context and yields runner events."""

    async def stop(self, *, session_id: UUID) -> bool:
        """Requests a running session execution to stop."""
        return False

    async def pause(self, *, session_id: UUID) -> bool:
        """Pauses a running session execution after its current step."""
        return False

    async def resume(self, *, session_id: UUID) -> bool:
        """Resumes a paused session execution."""
        return False
