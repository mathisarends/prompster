import asyncio
import json
from uuid import UUID

import pytest

from backend.features.session.application import AssistantMessageChunk
from backend.features.session.domain import InvalidPhaseTransitionError
from backend.features.session.presentation.event_stream import (
    encode_session_event,
    session_events,
)
from backend.features.session.presentation.schemas.streams.events import (
    AssistantMessageChunkEvent,
)

_CHUNK = AssistantMessageChunk(message_id=UUID(int=1), chunk="Hallo")


def test_encoded_events_use_the_names_of_the_stream_contract() -> None:
    assert json.loads(encode_session_event(_CHUNK)) == {
        "type": "message.assistant_chunk",
        "messageId": str(UUID(int=1)),
        "chunk": "Hallo",
    }


def test_session_events_restore_the_events_a_worker_encoded() -> None:
    async def updates():
        yield encode_session_event(_CHUNK)

    async def collect():
        return [event async for event in session_events(updates())]

    assert asyncio.run(collect()) == [
        AssistantMessageChunkEvent(message_id=UUID(int=1), chunk="Hallo")
    ]


def test_session_events_let_failures_reach_the_stream() -> None:
    async def failing_updates():
        raise InvalidPhaseTransitionError("questions unanswered")
        yield

    async def collect():
        return [event async for event in session_events(failing_updates())]

    with pytest.raises(InvalidPhaseTransitionError):
        asyncio.run(collect())
