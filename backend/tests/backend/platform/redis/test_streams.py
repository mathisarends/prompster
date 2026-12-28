import asyncio
import os
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio

from backend.platform.redis import RedisStreams
from backend.shared.streams import StreamEntry

_NAMES_OF_TEST_STREAMS = "test:streams"


@pytest_asyncio.fixture
async def streams() -> AsyncIterator[RedisStreams]:
    url = os.getenv("TEST_REDIS_URL")
    if not url:
        pytest.skip("Set TEST_REDIS_URL to exercise the Redis streams")
    redis = RedisStreams.connect(url)
    yield redis
    await redis.aclose()


async def _stream_no_earlier_run_wrote_to(streams: RedisStreams) -> str:
    number = await streams.append(
        _NAMES_OF_TEST_STREAMS, {"used": "1"}, max_entries=1, keep_seconds=60
    )
    return f"test:stream:{number}"


@pytest.mark.asyncio
async def test_entries_are_read_in_order_after_the_cursor(
    streams: RedisStreams,
) -> None:
    stream = await _stream_no_earlier_run_wrote_to(streams)
    first = await streams.append(stream, {"n": "1"}, max_entries=10, keep_seconds=30)
    second = await streams.append(stream, {"n": "2"}, max_entries=10, keep_seconds=30)

    from_the_start = await streams.read(stream, after=None, wait_seconds=1)
    after_the_first = await streams.read(stream, after=first, wait_seconds=1)

    assert from_the_start == [
        StreamEntry(cursor=first, fields={"n": "1"}),
        StreamEntry(cursor=second, fields={"n": "2"}),
    ]
    assert after_the_first == [StreamEntry(cursor=second, fields={"n": "2"})]


@pytest.mark.asyncio
async def test_a_read_that_began_before_an_entry_receives_it(
    streams: RedisStreams,
) -> None:
    stream = await _stream_no_earlier_run_wrote_to(streams)
    first = await streams.append(stream, {"n": "1"}, max_entries=10, keep_seconds=30)
    reading = asyncio.create_task(streams.read(stream, after=first, wait_seconds=5))

    second = await streams.append(stream, {"n": "2"}, max_entries=10, keep_seconds=30)

    async with asyncio.timeout(10):
        received = await reading
    assert received == [StreamEntry(cursor=second, fields={"n": "2"})]


@pytest.mark.asyncio
async def test_reading_a_silent_stream_returns_nothing_after_the_wait(
    streams: RedisStreams,
) -> None:
    stream = await _stream_no_earlier_run_wrote_to(streams)

    assert await streams.read(stream, after=None, wait_seconds=0.05) == []


@pytest.mark.asyncio
async def test_a_wait_longer_than_the_default_timeout_of_the_client_ends_quietly(
    streams: RedisStreams,
) -> None:
    stream = await _stream_no_earlier_run_wrote_to(streams)

    assert await streams.read(stream, after=None, wait_seconds=6) == []


@pytest.mark.asyncio
async def test_only_the_newest_entries_are_kept(streams: RedisStreams) -> None:
    stream = await _stream_no_earlier_run_wrote_to(streams)
    for number in range(300):
        await streams.append(stream, {"n": str(number)}, max_entries=1, keep_seconds=30)

    kept = await streams.read(stream, after=None, wait_seconds=1)

    assert len(kept) < 300
    assert kept[-1].fields == {"n": "299"}


@pytest.mark.asyncio
async def test_a_stream_is_deleted_once_nothing_was_added_for_the_kept_time(
    streams: RedisStreams,
) -> None:
    stream = await _stream_no_earlier_run_wrote_to(streams)
    await streams.append(stream, {"n": "1"}, max_entries=10, keep_seconds=1)

    # smelt: ignore-next[tests/real-time-wait] -- Redis expires keys in real time, one second at the least
    await asyncio.sleep(1.5)

    assert await streams.read(stream, after=None, wait_seconds=0.05) == []
