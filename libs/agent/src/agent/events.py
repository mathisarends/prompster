from collections.abc import Iterator
from typing import TypeAliasType, get_args, get_origin

from harnessed.events import Compaction, Session, Text, Tool
from harnessed.events.stream import TurnResultEvent

from agent.activity import ToolCallAnnouncedEvent
from agent.conversation import AssistantRepliedEvent
from agent.deck import (
    DeckCreatedEvent,
    DeckTracksAddedEvent,
    DeckTracksRemovedEvent,
    DeckTracksReplacedEvent,
)
from agent.onboarding import QuestionAskedEvent
from agent.research import PlaylistsFoundEvent, SpotifyRetryEvent, TracksFoundEvent

type _TextEvent = Text.DeltaEvent | AssistantRepliedEvent
type _ToolCallEvent = ToolCallAnnouncedEvent | Tool.CallFinishedEvent
type _ResearchEvent = TracksFoundEvent | PlaylistsFoundEvent | SpotifyRetryEvent
type _DeckEvent = (
    DeckCreatedEvent
    | DeckTracksAddedEvent
    | DeckTracksRemovedEvent
    | DeckTracksReplacedEvent
)
type _CompactionEvent = (
    Compaction.StartedEvent | Compaction.AppliedEvent | Compaction.FinishedEvent
)
type _RunControlEvent = Session.StatusChangedEvent | TurnResultEvent[None]

type AgentEvent = (
    _TextEvent
    | _ToolCallEvent
    | _ResearchEvent
    | _DeckEvent
    | QuestionAskedEvent
    | _CompactionEvent
    | _RunControlEvent
)


def _event_types(union: TypeAliasType) -> Iterator[type]:
    for member in get_args(union.__value__):
        if isinstance(member, TypeAliasType):
            yield from _event_types(member)
        else:
            yield get_origin(member) or member


AGENT_EVENT_TYPES = tuple(_event_types(AgentEvent))
