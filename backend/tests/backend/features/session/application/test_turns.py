import asyncio
from collections.abc import AsyncGenerator
from uuid import UUID

import pytest
from doubles.runs import (
    CountingRunSignal,
    InMemoryRunFeed,
    InMemoryRunInbox,
    InMemoryRunQueue,
)
from doubles.scopes import scoped
from doubles.sessions import FakeMessageAttachmentStore, FakeSessionRepository

from backend.features.session.application import (
    Conversation,
    Run,
    RunCommand,
    RunFailedError,
    RunFailure,
    RunInProgressError,
    RunInterruptedError,
    RunKey,
    RunKind,
    RunQueue,
    Turns,
)
from backend.features.session.domain import (
    PlaylistTrackNotFoundError,
    Session,
    SessionAccessDeniedError,
    UserMessage,
)

_OWNER_ID = UUID(int=7)
_RUN_ID = UUID(int=70)


class _Deployment:
    def __init__(self, session: Session, *runs: Run) -> None:
        self.repository = FakeSessionRepository(session)
        self.queue = InMemoryRunQueue(*runs)
        self.inbox = InMemoryRunInbox()
        self.feed = InMemoryRunFeed(max_wait_seconds=0.01)
        self.signal = CountingRunSignal()
        conversation = Conversation(
            sessions=self.repository,
            runs=self.queue,
            inbox=self.inbox,
            message_attachment_store=FakeMessageAttachmentStore(),
        )
        self.turns = Turns(
            conversations=scoped(Conversation, conversation),
            runs=scoped(RunQueue, self.queue),
            feed=self.feed,
            signal=self.signal,
        )

    async def run_as_a_worker(self, *payloads: str) -> Run:
        while not self.queue.queued:
            await asyncio.sleep(0)
        run = await self.queue.claim(lease_seconds=60)
        assert run is not None
        for payload in payloads:
            await self.feed.publish(run.key, payload)
        await self.queue.remove(run.id)
        await self.feed.close(run.key)
        return run


def _session() -> Session:
    return Session.create(title="Roadtrip", owner_id=_OWNER_ID)


def _running(session: Session) -> Run:
    return Run(id=_RUN_ID, session_id=session.id, kind=RunKind.MESSAGE)


async def _collect(updates: AsyncGenerator[str]) -> list[str]:
    return [update async for update in updates]


@pytest.mark.asyncio
async def test_a_message_is_queued_and_its_turn_followed_until_the_worker_ends_it() -> (
    None
):
    session = _session()
    deployment = _Deployment(session)

    updates, run = await asyncio.gather(
        _collect(
            deployment.turns.send_message(
                session_id=session.id,
                user_id=_OWNER_ID,
                content="Sommerhits",
                model_id="gpt-6-terra-US",
            )
        ),
        deployment.run_as_a_worker("started", "completed"),
    )

    assert updates == ["started", "completed"]
    assert run.kind is RunKind.MESSAGE
    assert run.model_id == "gpt-6-terra-US"
    assert deployment.signal.notified == 1
    assert [
        entry.content for entry in session.entries if isinstance(entry, UserMessage)
    ] == ["Sommerhits"]


@pytest.mark.asyncio
async def test_completing_the_onboarding_queues_an_onboarding_turn() -> None:
    session = _session()
    deployment = _Deployment(session)

    updates, run = await asyncio.gather(
        _collect(
            deployment.turns.complete_onboarding(
                session_id=session.id, user_id=_OWNER_ID
            )
        ),
        deployment.run_as_a_worker("snapshot"),
    )

    assert updates == ["snapshot"]
    assert run.kind is RunKind.ONBOARDING
    assert deployment.signal.notified == 1


@pytest.mark.asyncio
async def test_a_session_with_a_running_turn_takes_no_second_message() -> None:
    session = _session()
    deployment = _Deployment(session, _running(session))

    with pytest.raises(RunInProgressError):
        await _collect(
            deployment.turns.send_message(
                session_id=session.id, user_id=_OWNER_ID, content="Noch eins"
            )
        )

    assert deployment.signal.notified == 0


@pytest.mark.asyncio
async def test_watching_replays_the_turn_from_its_first_update() -> None:
    session = _session()
    run = _running(session)
    deployment = _Deployment(session, run)
    await deployment.feed.publish(run.key, "started")
    await deployment.feed.publish(run.key, "chunk")
    await deployment.feed.close(run.key)

    updates = await _collect(
        deployment.turns.watch(session_id=session.id, user_id=_OWNER_ID, run_id=run.id)
    )

    assert updates == ["started", "chunk"]


@pytest.mark.asyncio
async def test_watching_ends_when_the_turn_is_gone_and_its_feed_stays_silent() -> None:
    session = _session()
    deployment = _Deployment(session)

    updates = await _collect(
        deployment.turns.watch(session_id=session.id, user_id=_OWNER_ID, run_id=_RUN_ID)
    )

    assert updates == []


@pytest.mark.asyncio
async def test_watching_waits_while_the_turn_is_still_queued() -> None:
    session = _session()
    run = _running(session)
    deployment = _Deployment(session, run)

    async def end_the_turn_after_a_silent_wait() -> None:
        await asyncio.sleep(0.05)
        await deployment.run_as_a_worker("late")

    updates, _ = await asyncio.gather(
        _collect(
            deployment.turns.watch(
                session_id=session.id, user_id=_OWNER_ID, run_id=run.id
            )
        ),
        end_the_turn_after_a_silent_wait(),
    )

    assert updates == ["late"]


@pytest.mark.asyncio
async def test_only_the_owner_watches_a_turn() -> None:
    session = _session()
    run = _running(session)
    deployment = _Deployment(session, run)
    await deployment.feed.publish(run.key, "private")

    with pytest.raises(SessionAccessDeniedError):
        await _collect(
            deployment.turns.watch(
                session_id=session.id, user_id=UUID(int=8), run_id=run.id
            )
        )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("failure", "expected"),
    [
        (
            RunFailure.of(PlaylistTrackNotFoundError("Track 3 fehlt")),
            PlaylistTrackNotFoundError,
        ),
        (
            RunFailure.of(RunInterruptedError("The worker stopped.")),
            RunInterruptedError,
        ),
    ],
)
async def test_a_failure_the_turn_reports_is_raised_as_the_same_error(
    failure: RunFailure, expected: type[Exception]
) -> None:
    session = _session()
    run = _running(session)
    deployment = _Deployment(session, run)
    await deployment.feed.publish(run.key, "started")
    await deployment.feed.close(run.key, failure=failure)
    received: list[str] = []

    with pytest.raises(expected, match=failure.message):
        async for update in deployment.turns.watch(
            session_id=session.id, user_id=_OWNER_ID, run_id=run.id
        ):
            received.append(update)

    assert received == ["started"]


@pytest.mark.asyncio
async def test_an_unknown_failure_is_raised_without_its_message() -> None:
    session = _session()
    run = _running(session)
    deployment = _Deployment(session, run)
    await deployment.feed.close(
        run.key, failure=RunFailure.of(ConnectionError("secret host"))
    )

    with pytest.raises(RunFailedError) as failed:
        await _collect(
            deployment.turns.watch(
                session_id=session.id, user_id=_OWNER_ID, run_id=run.id
            )
        )

    assert str(failed.value) == "The turn failed."


@pytest.mark.asyncio
async def test_a_command_reaches_the_inbox_of_the_running_turn() -> None:
    session = _session()
    run = _running(session)
    deployment = _Deployment(session, run)

    delivered = await deployment.turns.control(
        session_id=session.id, user_id=_OWNER_ID, command=RunCommand.STOP
    )

    assert delivered is True
    assert deployment.inbox.sent == [
        (RunKey(session_id=session.id, run_id=run.id), RunCommand.STOP)
    ]


@pytest.mark.asyncio
async def test_a_command_for_an_idle_session_is_not_delivered() -> None:
    session = _session()
    deployment = _Deployment(session)

    delivered = await deployment.turns.control(
        session_id=session.id, user_id=_OWNER_ID, command=RunCommand.PAUSE
    )

    assert delivered is False
    assert deployment.inbox.sent == []
