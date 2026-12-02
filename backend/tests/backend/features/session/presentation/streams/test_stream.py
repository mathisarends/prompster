import asyncio
from uuid import UUID

import pytest

from backend.features.session.application import SessionAssistantMessageChunk
from backend.features.session.domain import InvalidSessionPhaseTransitionError
from backend.features.session.presentation.streams.events import (
    AssistantMessageChunkEvent,
)
from backend.features.session.presentation.streams.stream import session_events


def test_session_events_map_application_events() -> None:
    async def events():
        yield SessionAssistantMessageChunk(message_id=UUID(int=1), chunk="Hallo")

    async def collect():
        return [event async for event in session_events(events())]

    assert asyncio.run(collect()) == [
        AssistantMessageChunkEvent(message_id=UUID(int=1), chunk="Hallo")
    ]


def test_session_events_let_failures_reach_the_stream() -> None:
    async def failing_events():
        raise InvalidSessionPhaseTransitionError("questions unanswered")
        yield

    async def collect():
        return [event async for event in session_events(failing_events())]

    with pytest.raises(InvalidSessionPhaseTransitionError):
        asyncio.run(collect())
