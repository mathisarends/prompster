from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, contextmanager
from datetime import UTC, datetime
from typing import Any
from unittest.mock import Mock
from uuid import UUID

from canon import Application
from canon.integrations.ws.testing import WebSocketClient
from dishka import Provider, Scope, provide
from doubles.runs import InMemoryRunQueue, RunnerWaitingForStop
from doubles.sessions import FakeMessageAttachmentStore, FakeSessionRepository
from doubles.streams import InMemoryStreams
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.env import EnvSettings
from backend.features.session.application import (
    AbandonedRuns,
    Conversation,
    ExecuteRun,
    MessageAttachmentStore,
    RunCommand,
    RunFeed,
    RunInbox,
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
from backend.features.session.presentation import SessionStreams, TurnWorker
from backend.presentation.authentication import AuthCookieSettings, CookieIdentity
from backend.shared.authentication import TokenIssuer, TokenPayload
from backend.shared.streams import Streams

_USER_ID = UUID(int=3)
_ORIGIN = EnvSettings().frontend_base_url
_PATH = "/api/v1/sessions/rpc"
_HEADERS = {"origin": _ORIGIN, "cookie": "access=token"}


class _Dependencies(Provider):
    identity = provide(CookieIdentity, scope=Scope.APP)
    conversation = provide(Conversation, scope=Scope.REQUEST)
    turns = provide(Turns, scope=Scope.APP)
    turn = provide(Turn, scope=Scope.APP)
    execute_run = provide(ExecuteRun, scope=Scope.APP)
    abandoned_runs = provide(AbandonedRuns, scope=Scope.REQUEST)
    run_feed = provide(StreamRunFeed, provides=RunFeed, scope=Scope.APP)
    run_inbox = provide(StreamRunInbox, provides=RunInbox, scope=Scope.APP)
    run_signal = provide(StreamRunSignal, provides=RunSignal, scope=Scope.APP)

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
        return RunWorkerOptions(concurrency=2)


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
        self.api = Application(SessionStreams, dependencies)
        self.worker = Application(TurnWorker, dependencies)

    @asynccontextmanager
    async def _run_worker(self) -> AsyncIterator[None]:
        async with self.worker.open() as runtime, runtime.workers():
            yield

    @contextmanager
    def running(self) -> Iterator[TestClient]:
        with TestClient(create_app(self.api)) as client:
            assert client.portal is not None
            with client.portal.wrap_async_context_manager(self._run_worker()):
                yield client

    def message(self) -> dict[str, Any]:
        return {"sessionId": str(self.session.id), "content": "Hallo"}


def test_a_worker_runs_the_turn_that_the_api_queued() -> None:
    deployment = _Deployment(Session.create(title="", owner_id=_USER_ID))
    deployment.runner.may_finish.set()

    with (
        deployment.running() as client,
        client.websocket_connect(_PATH, headers=_HEADERS) as socket,
    ):
        rpc = WebSocketClient(deployment.api, socket)
        events = list(
            rpc.stream(SessionStreams.send_message, message=deployment.message())
        )

    titles = [event for event in events if event.type == "session.title_generated"]
    assert [event.title for event in titles] == ["Sommerhits"]
    assert [event.type for event in events if event not in titles] == [
        "message.assistant_started",
        "message.assistant_chunk",
        "message.assistant_chunk",
        "message.assistant_completed",
    ]
    assert deployment.sessions.saved_sessions[-1].title == "Sommerhits"
    assert deployment.queue.claimed == []


def test_the_turn_survives_its_socket_and_can_be_watched_and_stopped() -> None:
    deployment = _Deployment(Session.create(title="Deck", owner_id=_USER_ID))
    session_id = deployment.session.id

    with deployment.running() as client:
        with client.websocket_connect(_PATH, headers=_HEADERS) as socket:
            rpc = WebSocketClient(deployment.api, socket)
            original = rpc.stream(
                SessionStreams.send_message, message=deployment.message()
            )
            assert next(original).type == "message.assistant_started"
            original.close()

        run_id = deployment.queue.claimed[0].id
        with client.websocket_connect(_PATH, headers=_HEADERS) as watcher:
            events = WebSocketClient(deployment.api, watcher).stream(
                SessionStreams.watch_run, session_id=session_id, run_id=run_id
            )
            replayed = [next(events), next(events)]
            with client.websocket_connect(_PATH, headers=_HEADERS) as controller:
                WebSocketClient(deployment.api, controller).call(
                    SessionStreams.stop_run, session_id=session_id
                )
            replayed.extend(events)

    assert [event.type for event in replayed] == [
        "message.assistant_started",
        "message.assistant_chunk",
        "message.assistant_cancelled",
    ]
    assert deployment.runner.received == [RunCommand.STOP]
    assert deployment.queue.claimed == []
