from collections.abc import AsyncGenerator
from contextlib import aclosing

from pydantic import TypeAdapter

from backend.features.session.application import Event
from backend.features.session.presentation.mappers.events import (
    to_session_stream_event,
)
from backend.features.session.presentation.schemas.streams.events import (
    SessionStreamEvent,
)

_STREAM_EVENT_ADAPTER: TypeAdapter[SessionStreamEvent] = TypeAdapter(SessionStreamEvent)


def encode_session_event(event: Event) -> str:
    return to_session_stream_event(event).model_dump_json(by_alias=True)


async def session_events(
    updates: AsyncGenerator[str],
) -> AsyncGenerator[SessionStreamEvent]:
    async with aclosing(updates):
        async for update in updates:
            yield _STREAM_EVENT_ADAPTER.validate_json(update)
