import asyncio
import json
from datetime import UTC, datetime
from typing import Any
from unittest.mock import Mock
from uuid import UUID

import pytest
from dishka import Provider, Scope, alias, provide
from doubles.runs import InMemoryRunQueue, RunnerWaitingForStop, ScriptedRunner
from doubles.sessions import FakeMessageAttachmentStore, FakeSessionRepository
from doubles.streams import InMemoryStreams
from fastapi import FastAPI
from fastapi_canon import Application, Feature, Scoped, Worker
from fastapi_canon.testing import WebSocketTestClient, running

from backend.composition import runner_logging
from backend.env import EnvSettings
from backend.features.session.application import (
    AbandonedRuns,
    Conversation,
    ExecuteRun,
    MessageAttachmentStore,
    Run,
    RunCommand,
    RunFeed,
    RunInbox,
    RunKind,
    Runner,
    RunQueue,
    RunQueued,
    RunSignal,
    RunWorkerOptions,
    SpotifyExport,
    TitleGenerator,
    Turn,
    Turns,
)
from backend.features.session.domain import Session, SessionRepository
from backend.features.session.infrastructure.runs.streams import (
    StreamRunFeed,
    StreamRunInbox,
    StreamRunSignal,
)
from backend.features.session.presentation import background, streams_router
from backend.shared.authentication import AuthCookieSettings, TokenIssuer, TokenPayload
from backend.shared.scopes import UnitOfWork
from backend.shared.streams import Streams

_USER_ID = UUID(int=3)
_ORIGIN = "http://app.test"
_PATH = "/api/v1/sessions/rpc"
_HEADERS = {"origin": _ORIGIN, "cookie": "access=token"}


class _Dependencies(Provider):
    conversation = provide(Conversation, scope=Scope.REQUEST)
    turns = provide(Turns, scope=Scope.APP)
    turn = provide(Turn, scope=Scope.APP)
    execute_run = provide(ExecuteRun, scope=Scope.APP)
    abandoned_runs = provide(AbandonedRuns, scope=Scope.REQUEST)
    run_feed = provide(StreamRunFeed, provides=RunFeed, scope=Scope.APP)
    run_inbox = provide(StreamRunInbox, provides=RunInbox, scope=Scope.APP)
    run_signal = provide(StreamRunSignal, provides=RunSignal, scope=Scope.APP)
    conversations = alias(
        source=Scoped[Conversation], provides=UnitOfWork[Conversation]
    )
    stored_sessions = alias(
        source=Scoped[SessionRepository], provides=UnitOfWork[SessionRepository]
    )
    queues = alias(source=Scoped[RunQueue], provides=UnitOfWork[RunQueue])
    turn_scopes = alias(source=Scoped[Turn], provides=UnitOfWork[Turn])

    def __init__(
        self,
        *,
        sessions: SessionRepository,
        queue: RunQueue,
        streams: Streams,
        runner: Runner,
    ) -> None:
        super().__init__()
        self._sessions = sessions
        self._queue = queue
        self._streams = streams
        self._runner = runner

    @provide(scope=Scope.APP)
    def cookies(self) -> AuthCookieSettings:
        settings = Mock(spec=AuthCookieSettings)
        settings.access_token_name = "access"
        return settings

    @provide(scope=Scope.APP)
    def tokens(self) -> TokenIssuer:
        tokens = Mock(spec=TokenIssuer)
        tokens.validate.return_value = TokenPayload(
            user_id=_USER_ID, expires_at=datetime(2100, 1, 1, tzinfo=UTC)
        )
        return tokens

    @provide(scope=Scope.APP)
    def env(self) -> EnvSettings:
        return EnvSettings(frontend_base_url=_ORIGIN)

    @provide(scope=Scope.REQUEST)
    def exporter(self) -> SpotifyExport:
        return Mock(spec=SpotifyExport)

    @provide(scope=Scope.APP)
    def streams(self) -> Streams:
        return self._streams

    @provide(scope=Scope.REQUEST)
    def sessions(self) -> SessionRepository:
        return self._sessions

    @provide(scope=Scope.REQUEST)
    def queue(self) -> RunQueue:
        return self._queue

    @provide(scope=Scope.APP)
    def runner(self) -> Runner:
        return self._runner

    @provide(scope=Scope.APP)
    def attachments(self) -> MessageAttachmentStore:
        return FakeMessageAttachmentStore()

    @provide(scope=Scope.APP)
    def titles(self) -> TitleGenerator:
        titles = Mock(spec=TitleGenerator)
        titles.generate.return_value = "Sommerhits"
        return titles

    @provide(scope=Scope.APP)
    def queued(self) -> RunQueued:
        return RunQueued()

    @provide(scope=Scope.APP)
    def options(self) -> RunWorkerOptions:
        return RunWorkerOptions(concurrency=2, lease_seconds=0.6)


class _Deployment:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.runner = RunnerWaitingForStop()
        self.sessions = FakeSessionRepository(session)
        self.queue = InMemoryRunQueue()
        dependencies = _Dependencies(
            sessions=self.sessions,
            queue=self.queue,
            streams=InMemoryStreams(),
            runner=self.runner,
        )
        feature = Feature(
            name="session",
            routers=[streams_router],
            providers=[dependencies],
        )
        self.api = Application(features=[feature], prefix="/api/v1").build(FastAPI())
        self.worker = Worker("runner", features=[feature], background=[background])

    def message(self) -> dict[str, Any]:
        return {"sessionId": str(self.session.id), "content": "Hallo"}


def _types(events: list[dict[str, Any]]) -> list[str]:
    return [event["type"] for event in events]


def test_a_worker_runs_the_turn_that_the_api_queued() -> None:
    deployment = _Deployment(Session.create(title="", owner_id=_USER_ID))
    deployment.runner.may_finish.set()

    async def run() -> list[dict[str, Any]]:
        async with (
            asyncio.timeout(10),
            running(deployment.worker),
            running(deployment.api),
            WebSocketTestClient(deployment.api, _PATH, headers=_HEADERS) as rpc,
            rpc.stream("session.send_message", deployment.message()) as events,
        ):
            return [event async for event in events]

    events = asyncio.run(run())

    titles = [event for event in events if event["type"] == "session.title_generated"]
    assert [event["title"] for event in titles] == ["Sommerhits"]
    assert _types([event for event in events if event not in titles]) == [
        "message.assistant_started",
        "message.assistant_chunk",
        "message.assistant_chunk",
        "message.assistant_completed",
    ]
    assert deployment.sessions.saved_sessions[-1].title == "Sommerhits"
    assert deployment.queue.claimed == []


@pytest.mark.asyncio
async def test_worker_renews_a_claim_while_the_turn_is_running() -> None:
    deployment = _Deployment(Session.create(title="Deck", owner_id=_USER_ID))
    async with (
        asyncio.timeout(10),
        running(deployment.worker),
        running(deployment.api),
        WebSocketTestClient(deployment.api, _PATH, headers=_HEADERS) as rpc,
        rpc.stream("session.send_message", deployment.message()) as events,
    ):
        await events.next(timeout_seconds=5)
        while not deployment.queue.renewed:
            await asyncio.sleep(0.01)
        assert set(deployment.queue.renewed) == {deployment.queue.claimed[0].id}
        deployment.runner.may_finish.set()
        remaining = [event async for event in events]
        assert _types(remaining)[-1] == "message.assistant_completed"


def test_the_turn_survives_its_socket_and_can_be_watched_and_stopped() -> None:
    deployment = _Deployment(Session.create(title="Deck", owner_id=_USER_ID))
    session_id = str(deployment.session.id)

    async def run() -> list[dict[str, Any]]:
        async with (
            asyncio.timeout(10),
            running(deployment.worker),
            running(deployment.api),
        ):
            async with (
                WebSocketTestClient(deployment.api, _PATH, headers=_HEADERS) as rpc,
                rpc.stream("session.send_message", deployment.message()) as events,
            ):
                await events.next(timeout_seconds=5)
            run_id = str(deployment.queue.claimed[0].id)
            async with (
                WebSocketTestClient(deployment.api, _PATH, headers=_HEADERS) as rpc,
                rpc.stream(
                    "session.watch_run", {"sessionId": session_id, "runId": run_id}
                ) as events,
            ):
                replayed = [
                    await events.next(timeout_seconds=5),
                    await events.next(timeout_seconds=5),
                ]
                await rpc.request("session.stop_run", {"sessionId": session_id})
                return replayed + [event async for event in events]

    events = asyncio.run(run())

    assert _types(events) == [
        "message.assistant_started",
        "message.assistant_chunk",
        "message.assistant_cancelled",
    ]
    assert deployment.runner.received == [RunCommand.STOP]
    assert deployment.queue.claimed == []


def test_a_failed_turn_is_one_failed_job_and_a_routine_cleanup_stays_quiet(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("ENV", "prod")
    monkeypatch.setenv("LOG_LEVEL", "INFO")
    session = Session.create(title="Deck", owner_id=_USER_ID)
    failing = Run(id=UUID(int=40), session_id=session.id, kind=RunKind.MESSAGE)
    abandoned = Run(id=UUID(int=41), session_id=UUID(int=5), kind=RunKind.MESSAGE)
    queue = InMemoryRunQueue(failing)
    queue.expired = [abandoned]
    worker = Worker(
        "runner",
        integrations=[runner_logging(EnvSettings())],
        features=[
            Feature(
                name="session",
                providers=[
                    _Dependencies(
                        sessions=FakeSessionRepository(session),
                        queue=queue,
                        streams=InMemoryStreams(),
                        runner=ScriptedRunner(
                            error=ConnectionError("model unavailable")
                        ),
                    )
                ],
            )
        ],
        background=[background],
    )

    async def run() -> None:
        async with asyncio.timeout(10), running(worker):
            while queue.queued or queue.claimed or queue.expired:
                await asyncio.sleep(0.01)

    asyncio.run(run())

    records = [json.loads(line) for line in capsys.readouterr().err.splitlines()]
    [failed] = [item for item in records if item.get("job_name") == "execute_run"]
    assert failed["event"] == "job.failed"
    assert failed["level"] == "error"
    assert "ConnectionError: model unavailable" in failed["exception"]
    assert f"Run {failing.id} of session {session.id} failed" in failed["exception"]
    [cleanup] = [
        item for item in records if item.get("job_name") == "close_abandoned_runs"
    ]
    assert cleanup["event"] == "run.abandoned"
    assert cleanup["run_id"] == str(abandoned.id)
    assert cleanup["session_id"] == str(abandoned.session_id)
