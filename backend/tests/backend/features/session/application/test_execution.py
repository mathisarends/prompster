import asyncio
from collections.abc import AsyncGenerator, Callable
from unittest.mock import Mock
from uuid import UUID

import pytest
from doubles.runs import InMemoryRunFeed, InMemoryRunQueue
from doubles.scopes import scoped, scoped_from
from fastapi_canon import Scoped

from backend.features.session.application import (
    AbandonedRuns,
    AssistantMessageChunk,
    Event,
    ExecuteRun,
    Run,
    RunFailure,
    RunKind,
    RunQueue,
    RunUpdate,
    RunWorkerOptions,
    Turn,
)

_RUN = Run(id=UUID(int=40), session_id=UUID(int=4), kind=RunKind.MESSAGE)
_INTERRUPTED = RunFailure(
    error="RunInterruptedError", message="The worker stopped before the turn ended."
)


def _chunk(text: str) -> AssistantMessageChunk:
    return AssistantMessageChunk(message_id=UUID(int=41), chunk=text)


def _text_of(event: Event) -> str:
    assert isinstance(event, AssistantMessageChunk)
    return event.chunk


def _turn_yielding(events: Callable[[Run], AsyncGenerator[Event]]) -> Scoped[Turn]:
    turn = Mock(spec=Turn)
    turn.events.side_effect = events
    return scoped(Turn, turn)


def _no_turn_without_model_credentials() -> Turn:
    raise ValueError("OPENAI_API_KEY is required for OpenAI models.")


class _Deployment:
    def __init__(self, turn: Scoped[Turn], *, lease_seconds: float = 60.0) -> None:
        self._lease_seconds = lease_seconds
        self.queue = InMemoryRunQueue(_RUN)
        self.feed = InMemoryRunFeed()
        self.execute = ExecuteRun(
            turn=turn,
            feed=self.feed,
            runs=scoped(RunQueue, self.queue),
            options=RunWorkerOptions(lease_seconds=lease_seconds),
        )

    async def claim_and_execute(self) -> None:
        run = await self.queue.claim(lease_seconds=self._lease_seconds)
        assert run == _RUN
        await self.execute(run, encode=_text_of)

    def updates(self) -> list[RunUpdate]:
        return self.feed.updates_of(_RUN.key)


@pytest.mark.asyncio
async def test_the_events_of_a_turn_are_published_and_the_feed_closed() -> None:
    async def events(run: Run) -> AsyncGenerator[Event]:
        yield _chunk("Hal")
        yield _chunk("lo")

    deployment = _Deployment(_turn_yielding(events))

    await deployment.claim_and_execute()

    assert deployment.updates() == [
        RunUpdate(cursor="1", payload="Hal"),
        RunUpdate(cursor="2", payload="lo"),
        RunUpdate(cursor="3", closed=True),
    ]
    assert await deployment.queue.find_for_session(_RUN.session_id) is None


@pytest.mark.asyncio
async def test_a_failing_turn_closes_the_feed_with_its_error_and_frees_the_session() -> (
    None
):
    async def events(run: Run) -> AsyncGenerator[Event]:
        yield _chunk("Moment")
        raise ConnectionError("model unavailable")

    deployment = _Deployment(_turn_yielding(events))

    with pytest.raises(ConnectionError, match="model unavailable") as failed:
        await deployment.claim_and_execute()

    assert failed.value.__notes__ == [
        f"Run {_RUN.id} of session {_RUN.session_id} failed"
    ]
    assert deployment.updates() == [
        RunUpdate(cursor="1", payload="Moment"),
        RunUpdate(
            cursor="2",
            closed=True,
            failure=RunFailure(error="ConnectionError", message="model unavailable"),
        ),
    ]
    assert await deployment.queue.find_for_session(_RUN.session_id) is None


@pytest.mark.asyncio
async def test_a_turn_the_worker_cannot_build_fails_at_once_and_frees_the_session() -> (
    None
):
    deployment = _Deployment(scoped_from(Turn, _no_turn_without_model_credentials))

    with pytest.raises(ValueError, match="OPENAI_API_KEY is required"):
        await deployment.claim_and_execute()

    assert deployment.updates() == [
        RunUpdate(
            cursor="1",
            closed=True,
            failure=RunFailure(
                error="ValueError",
                message="OPENAI_API_KEY is required for OpenAI models.",
            ),
        )
    ]
    assert await deployment.queue.find_for_session(_RUN.session_id) is None


@pytest.mark.asyncio
async def test_a_turn_cancelled_with_its_worker_is_reported_as_interrupted() -> None:
    closed: list[str] = []

    async def events(run: Run) -> AsyncGenerator[Event]:
        try:
            yield _chunk("Moment")
            await asyncio.Event().wait()
        finally:
            closed.append("turn")

    deployment = _Deployment(_turn_yielding(events))
    execution = asyncio.create_task(deployment.claim_and_execute())
    async with asyncio.timeout(5):
        while not deployment.updates():
            await asyncio.sleep(0)

    execution.cancel()
    with pytest.raises(asyncio.CancelledError):
        async with asyncio.timeout(5):
            await execution

    assert closed == ["turn"]
    assert deployment.updates() == [
        RunUpdate(cursor="1", payload="Moment"),
        RunUpdate(cursor="2", closed=True, failure=_INTERRUPTED),
    ]
    assert await deployment.queue.find_for_session(_RUN.session_id) is None


@pytest.mark.asyncio
async def test_the_lease_is_renewed_before_it_expires() -> None:
    deployment = _Deployment(
        _turn_yielding(lambda run: _a_turn_outlasting_a_renewal(deployment.queue)),
        lease_seconds=0.03,
    )

    await deployment.claim_and_execute()

    assert set(deployment.queue.renewed) == {_RUN.id}


async def _a_turn_outlasting_a_renewal(
    queue: InMemoryRunQueue,
) -> AsyncGenerator[Event]:
    async with asyncio.timeout(5):
        while not queue.renewed:
            await asyncio.sleep(0.005)
    yield _chunk("Fertig")


@pytest.mark.asyncio
async def test_abandoned_runs_are_removed_and_their_feeds_closed_as_interrupted() -> (
    None
):
    queue = InMemoryRunQueue()
    queue.expired = [_RUN]
    feed = InMemoryRunFeed()

    closed = await AbandonedRuns(runs=queue, feed=feed).close()

    assert closed == 1
    assert feed.updates_of(_RUN.key) == [
        RunUpdate(cursor="1", closed=True, failure=_INTERRUPTED)
    ]
    assert queue.expired == []


@pytest.mark.asyncio
async def test_nothing_is_closed_while_every_worker_renews_its_lease() -> None:
    feed = InMemoryRunFeed()

    closed = await AbandonedRuns(runs=InMemoryRunQueue(_RUN), feed=feed).close()

    assert closed == 0
    assert feed.updates_of(_RUN.key) == []
