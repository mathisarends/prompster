import asyncio
from unittest.mock import Mock
from uuid import UUID

import pytest
from doubles.runs import InMemoryRunInbox
from doubles.scopes import scoped
from doubles.sessions import FakeSessionRepository

from backend.features.session.application import (
    AssistantMessageStarted,
    Run,
    RunKind,
    Runner,
    RunnerAssistantMessageChunk,
    TitleGenerator,
    Turn,
)
from backend.features.session.domain import Session, SessionRepository


@pytest.mark.asyncio
async def test_a_cancelled_turn_closes_its_runner_and_title_and_stores_nothing() -> (
    None
):
    session = Session.create(title="", owner_id=UUID(int=5))
    session.add_user_message(content="Sommerhits")
    repository = FakeSessionRepository(session)
    runner = Mock(spec=Runner)
    title_generator = Mock(spec=TitleGenerator)
    closed: list[str] = []

    async def runner_events(**kwargs):
        try:
            yield RunnerAssistantMessageChunk(chunk="Hallo")
            await asyncio.Event().wait()
        finally:
            closed.append("runner")

    async def generate_title(**kwargs):
        try:
            await asyncio.Event().wait()
        finally:
            closed.append("title")

    runner.run.side_effect = runner_events
    title_generator.generate.side_effect = generate_title
    turn = Turn(
        sessions=scoped(SessionRepository, repository),
        runner=runner,
        inbox=InMemoryRunInbox(),
        title_generator=title_generator,
    )
    events = turn.events(
        Run(id=UUID(int=50), session_id=session.id, kind=RunKind.MESSAGE)
    )

    first_event = await anext(events)
    await asyncio.sleep(0)
    await events.aclose()

    assert isinstance(first_event, AssistantMessageStarted)
    assert sorted(closed) == ["runner", "title"]
    assert repository.saved_sessions == []
