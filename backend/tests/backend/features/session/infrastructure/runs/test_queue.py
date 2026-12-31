import os
from collections.abc import AsyncIterator
from uuid import UUID

import pytest
import pytest_asyncio
from fastapi_canon import Application, Feature
from fastapi_canon.integrations.database import Database, Tables
from sqlalchemy import Column, MetaData, Table, Uuid
from sqlalchemy.ext.asyncio import AsyncSession

from backend.features.session.application import Run, RunInProgressError, RunKind
from backend.features.session.infrastructure.models import RunRow
from backend.features.session.infrastructure.runs.queue import SqlRunQueue

_FIRST_SESSION = UUID(int=1)
_SECOND_SESSION = UUID(int=2)
_ALREADY_EXPIRED = -1.0


@pytest_asyncio.fixture
async def queue() -> AsyncIterator[SqlRunQueue]:
    sessions = Table("sessions", MetaData(), Column("id", Uuid, primary_key=True))
    feature = Feature(name="session", integrations=[Tables(sessions, RunRow)])
    database = Database.for_test(url=os.getenv("TEST_POSTGRES_URI", "sqlite://"))
    composition = Application(features=[feature], integrations=[database])
    async with composition.container() as container, container() as request:
        orm = await request.get(AsyncSession)
        await orm.execute(
            sessions.insert(), [{"id": _FIRST_SESSION}, {"id": _SECOND_SESSION}]
        )
        yield SqlRunQueue(orm)


def _run(number: int, session_id: UUID, *, model_id: str | None = None) -> Run:
    return Run(
        id=UUID(int=100 + number),
        session_id=session_id,
        kind=RunKind.MESSAGE,
        model_id=model_id,
    )


@pytest.mark.asyncio
async def test_queued_runs_are_claimed_once_and_oldest_first(
    queue: SqlRunQueue,
) -> None:
    first = _run(1, _FIRST_SESSION, model_id="gpt-6-terra-US")
    second = Run(id=UUID(int=102), session_id=_SECOND_SESSION, kind=RunKind.ONBOARDING)
    await queue.add(first)
    await queue.add(second)

    claimed = [await queue.claim(lease_seconds=60) for _ in range(3)]

    assert claimed == [first, second, None]


@pytest.mark.asyncio
async def test_a_session_takes_one_run_at_a_time(queue: SqlRunQueue) -> None:
    running = _run(1, _FIRST_SESSION)
    await queue.add(running)

    with pytest.raises(RunInProgressError):
        await queue.add(_run(2, _FIRST_SESSION))

    assert await queue.find_for_session(_FIRST_SESSION) == running
    assert await queue.find_for_session(_SECOND_SESSION) is None


@pytest.mark.asyncio
async def test_a_removed_run_frees_its_session(queue: SqlRunQueue) -> None:
    finished = _run(1, _FIRST_SESSION)
    await queue.add(finished)

    await queue.remove(finished.id)
    await queue.add(_run(2, _FIRST_SESSION))

    assert await queue.find_for_session(_FIRST_SESSION) == _run(2, _FIRST_SESSION)


@pytest.mark.asyncio
async def test_only_runs_with_an_expired_lease_are_removed_as_expired(
    queue: SqlRunQueue,
) -> None:
    abandoned = _run(1, _FIRST_SESSION)
    await queue.add(abandoned)
    await queue.claim(lease_seconds=_ALREADY_EXPIRED)
    still_queued = _run(2, _SECOND_SESSION)
    await queue.add(still_queued)

    expired = await queue.remove_expired()

    assert expired == [abandoned]
    assert not await queue.renew(abandoned.id, lease_seconds=60)
    assert not await queue.remove(abandoned.id)
    assert not await queue.renew(still_queued.id, lease_seconds=60)
    assert await queue.find_for_session(_FIRST_SESSION) is None
    assert await queue.find_for_session(_SECOND_SESSION) == still_queued


@pytest.mark.asyncio
async def test_a_renewed_lease_keeps_the_run(queue: SqlRunQueue) -> None:
    running = _run(1, _FIRST_SESSION)
    await queue.add(running)
    await queue.claim(lease_seconds=_ALREADY_EXPIRED)

    assert await queue.renew(running.id, lease_seconds=60)

    assert await queue.remove_expired() == []
    assert await queue.find_for_session(_FIRST_SESSION) == running
