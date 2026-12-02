from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from types import MappingProxyType
from typing import Self
from uuid import UUID, uuid4

from backend.features.session.domain.errors import (
    ToolCallAlreadyResolvedError,
    ToolCallNotFoundError,
)
from backend.shared.ddd import Entity


class ToolActionType(StrEnum):
    ASK_ONBOARDING_QUESTION = "ask_onboarding_question"
    SEARCH_TRACKS = "search_tracks"
    SEARCH_PLAYLISTS = "search_playlists"
    ADD_DECK_TRACKS = "add_deck_tracks"
    REMOVE_DECK_TRACKS = "remove_deck_tracks"
    REPLACE_DECK_TRACKS = "replace_deck_tracks"
    GET_SPOTIFY_PLAYLIST_TRACKS = "get_spotify_playlist_tracks"
    SELF_REVIEW = "self_review"


@dataclass(frozen=True, slots=True)
class ToolFunction:
    name: str
    arguments: Mapping[str, object]
    status_label: str | None = None
    action_type: ToolActionType | None = None
    is_onboarding_question: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "arguments", MappingProxyType(dict(self.arguments)))


@dataclass(frozen=True, slots=True)
class ToolResultItem:
    """A single result a tool surfaced — preview metadata.

    Track results also carry the artist and Spotify track URI; playlists leave
    those unset.
    """

    title: str
    cover_url: str | None = None
    artist: str | None = None
    track_uri: str | None = None


@dataclass(frozen=True, slots=True)
class PendingCall:
    id: str
    function: ToolFunction


@dataclass(frozen=True, slots=True)
class CompletedCall:
    id: str
    function: ToolFunction
    result: str
    items: tuple[ToolResultItem, ...] = field(default_factory=tuple)


@dataclass(frozen=True, slots=True)
class FailedCall:
    id: str
    function: ToolFunction
    error: str


type ResolvedCall = CompletedCall | FailedCall
type ToolCall = PendingCall | ResolvedCall


class ToolCallSequence(Entity):
    def __init__(
        self,
        *,
        id: UUID,
        created_at: datetime,
        calls: list[ToolCall],
        label: str | None = None,
    ) -> None:
        super().__init__(id=id, created_at=created_at)
        self.calls = calls
        self.label = label

    @classmethod
    def create(cls, *, calls: list[ToolCall], label: str | None = None) -> Self:
        return cls(id=uuid4(), created_at=datetime.now(UTC), calls=calls, label=label)

    @classmethod
    def restore(
        cls,
        *,
        id: UUID,
        created_at: datetime,
        calls: list[ToolCall],
        label: str | None = None,
    ) -> Self:
        return cls(id=id, created_at=created_at, calls=calls, label=label)

    @property
    def is_complete(self) -> bool:
        return all(not is_pending(call) for call in self.calls)

    @property
    def pending_calls(self) -> list[PendingCall]:
        return [call for call in self.calls if isinstance(call, PendingCall)]

    def add(self, call: PendingCall) -> PendingCall:
        self.calls.append(call)
        return call

    def remove_last_pending(self) -> PendingCall | None:
        for index in range(len(self.calls) - 1, -1, -1):
            call = self.calls[index]
            if isinstance(call, PendingCall):
                return self.calls.pop(index)
        return None

    def resolve(
        self,
        tool_call_id: str,
        result: str,
        items: Sequence[ToolResultItem] = (),
    ) -> CompletedCall:
        index, pending = self._require_pending(tool_call_id)
        completed = CompletedCall(
            id=pending.id,
            function=pending.function,
            result=result,
            items=tuple(items),
        )
        self.calls[index] = completed
        return completed

    def fail(self, tool_call_id: str, error: str) -> FailedCall:
        index, pending = self._require_pending(tool_call_id)
        failed = FailedCall(id=pending.id, function=pending.function, error=error)
        self.calls[index] = failed
        return failed

    def get(self, tool_call_id: str) -> ToolCall:
        for call in self.calls:
            if call.id == tool_call_id:
                return call
        raise ToolCallNotFoundError(
            f"No tool call {tool_call_id!r} in sequence {self.id}."
        )

    def _require_pending(self, tool_call_id: str) -> tuple[int, PendingCall]:
        for index, call in enumerate(self.calls):
            if call.id != tool_call_id:
                continue
            if is_resolved(call):
                state = "completed" if isinstance(call, CompletedCall) else "failed"
                raise ToolCallAlreadyResolvedError(
                    f"Tool call {tool_call_id!r} is already {state}."
                )
            return index, call
        raise ToolCallNotFoundError(
            f"No tool call {tool_call_id!r} in sequence {self.id}."
        )


def is_pending(call: ToolCall) -> bool:
    return isinstance(call, PendingCall)


def is_resolved(call: ToolCall) -> bool:
    return not is_pending(call)
