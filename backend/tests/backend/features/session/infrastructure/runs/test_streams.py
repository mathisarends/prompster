import asyncio
from contextlib import aclosing
from uuid import UUID

import pytest
from doubles.streams import InMemoryStreams

from backend.features.session.application import (
    RunCommand,
    RunFailure,
    RunKey,
    RunUpdate,
)
from backend.features.session.infrastructure.runs.streams import (
    StreamRunFeed,
    StreamRunInbox,
    StreamRunSignal,
)

_KEY = RunKey(session_id=UUID(int=1), run_id=UUID(int=10))
_OTHER_RUN = RunKey(session_id=UUID(int=1), run_id=UUID(int=11))
_UPDATES = f"session:{_KEY.session_id}:run:{_KEY.run_id}:updates"


@pytest.mark.asyncio
async def test_published_updates_are_read_in_order_after_the_cursor() -> None:
    feed = StreamRunFeed(InMemoryStreams())
    await feed.publish(_KEY, "started")
    await feed.publish(_KEY, "chunk")
    await feed.publish(_OTHER_RUN, "elsewhere")

    from_the_start = await feed.read(_KEY, after=None, wait_seconds=1)
    after_the_first = await feed.read(
        _KEY, after=from_the_start[0].cursor, wait_seconds=1
    )

    assert from_the_start == [
        RunUpdate(cursor="1", payload="started"),
        RunUpdate(cursor="2", payload="chunk"),
    ]
    assert after_the_first == [RunUpdate(cursor="2", payload="chunk")]


@pytest.mark.asyncio
async def test_reading_a_silent_feed_returns_nothing_after_the_wait() -> None:
    feed = StreamRunFeed(InMemoryStreams())

    assert await feed.read(_KEY, after=None, wait_seconds=0.01) == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "failure", [None, RunFailure(error="RunInterruptedError", message="Stopped.")]
)
async def test_a_closed_feed_ends_with_its_failure(failure: RunFailure | None) -> None:
    feed = StreamRunFeed(InMemoryStreams())
    await feed.publish(_KEY, "started")

    await feed.close(_KEY, failure=failure)

    assert await feed.read(_KEY, after="1", wait_seconds=1) == [
        RunUpdate(cursor="2", closed=True, failure=failure)
    ]


@pytest.mark.asyncio
async def test_a_finished_feed_is_kept_for_ten_minutes_of_replay() -> None:
    streams = InMemoryStreams()
    feed = StreamRunFeed(streams)

    await feed.publish(_KEY, "started")
    kept_while_running = streams.kept_seconds[_UPDATES]
    await feed.close(_KEY)

    assert kept_while_running == 86_400
    assert streams.kept_seconds[_UPDATES] == 600


@pytest.mark.asyncio
async def test_a_run_receives_its_commands_including_earlier_ones() -> None:
    inbox = StreamRunInbox(InMemoryStreams())
    await inbox.send(_KEY, RunCommand.PAUSE)
    await inbox.send(_OTHER_RUN, RunCommand.STOP)
    received: list[RunCommand] = []

    async def receive_two() -> None:
        async for command in inbox.commands(_KEY):
            received.append(command)
            if len(received) == 2:
                return

    receiving = asyncio.create_task(receive_two())
    await inbox.send(_KEY, RunCommand.RESUME)
    async with asyncio.timeout(5):
        await receiving

    assert received == [RunCommand.PAUSE, RunCommand.RESUME]


@pytest.mark.asyncio
async def test_workers_are_notified_of_each_queued_run() -> None:
    signal = StreamRunSignal(InMemoryStreams())
    woken = 0

    async with asyncio.timeout(5), aclosing(signal.notifications()) as notifications:
        await signal.notify()
        async for _ in notifications:
            woken += 1
            if woken == 2:
                break
            await signal.notify()

    assert woken == 2
