from collections.abc import AsyncGenerator
from contextlib import aclosing

from backend.features.session.application import SessionEvent
from backend.features.session.presentation.streams.events import SessionStreamEvent
from backend.features.session.presentation.streams.mappers import (
    to_session_stream_event,
)


async def session_events(
    events: AsyncGenerator[SessionEvent],
) -> AsyncGenerator[SessionStreamEvent]:
    async with aclosing(events):
        async for event in events:
            yield to_session_stream_event(event)
