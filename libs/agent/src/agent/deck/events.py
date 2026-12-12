from enum import StrEnum

from harnessed import event
from harnessed.events import TransientEvent

from agent.deck.views import Deck, DeckTrack, TrackReplacement


class DeckEventKind(StrEnum):
    CREATED = "deck.created"
    TRACKS_ADDED = "deck.tracks.added"
    TRACKS_REMOVED = "deck.tracks.removed"
    TRACKS_REPLACED = "deck.tracks.replaced"


@event(DeckEventKind.CREATED)
class DeckCreatedEvent(TransientEvent):
    deck: Deck


@event(DeckEventKind.TRACKS_ADDED)
class DeckTracksAddedEvent(TransientEvent):
    deck_id: str
    tracks: tuple[DeckTrack, ...]


@event(DeckEventKind.TRACKS_REMOVED)
class DeckTracksRemovedEvent(TransientEvent):
    deck_id: str
    track_ids: tuple[str, ...]


@event(DeckEventKind.TRACKS_REPLACED)
class DeckTracksReplacedEvent(TransientEvent):
    deck_id: str
    replacements: tuple[TrackReplacement, ...]


type DeckChangedEvent = (
    DeckCreatedEvent
    | DeckTracksAddedEvent
    | DeckTracksRemovedEvent
    | DeckTracksReplacedEvent
)

DECK_EVENTS = (
    DeckCreatedEvent,
    DeckTracksAddedEvent,
    DeckTracksRemovedEvent,
    DeckTracksReplacedEvent,
)
