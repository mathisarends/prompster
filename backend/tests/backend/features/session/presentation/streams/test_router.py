import asyncio
from collections.abc import AsyncIterator, Callable
from datetime import UTC, datetime
from typing import Any, cast, get_args
from unittest.mock import Mock
from uuid import UUID

import pytest
from dishka import Provider, Scope, provide
from fastapi import FastAPI
from fastapi_canon import Composition, Feature
from fastapi_canon.websockets import RpcRejection
from fastapi_canon.websockets.testing import RpcTestClient, RpcTestError

from backend.env import EnvSettings
from backend.features.auth.presentation import AuthCookieSettings
from backend.features.session.application import (
    ActiveRuns,
    AssistantMessageChunk,
    Conversation,
    MessageAttachmentStore,
    RunCommand,
    Runner,
    RunnerAssistantMessageChunk,
    RunnerCancelled,
    SpotifyExport,
    TitleGenerator,
)
from backend.features.session.domain import (
    EmptyPlaylistError,
    PendingToolCallsError,
    PlaylistTrackLimitExceededError,
    PlaylistTrackNotFoundError,
    Session,
    SessionNotFoundError,
    SessionRepository,
)
from backend.features.session.presentation import SESSION_ERRORS, session_socket
from backend.features.session.presentation.streams.events import (
    PlaylistPayload,
    SessionSnapshotPayload,
    SessionStreamEvent,
)
from backend.shared.authentication import (
    SessionExpiredError,
    TokenIssuer,
    TokenPayload,
)

_USER_ID = UUID(int=3)
_SESSION_ID = UUID(int=2)
_ORIGIN = "http://app.test"
_PATH = "/api/v1/sessions/rpc"
_HEADERS = {"origin": _ORIGIN, "cookie": "access=token"}
_FAR_FUTURE = datetime(2100, 1, 1, tzinfo=UTC)
_FAR_PAST = datetime(2000, 1, 1, tzinfo=UTC)


class _ConversationStub:
    def __init__(self) -> None:
        self.received: dict[str, Any] | None = None

    async def send_message(self, **kwargs) -> AsyncIterator:
        self.received = kwargs
        yield AssistantMessageChunk(message_id=UUID(int=5), chunk="Hallo")

    async def control_run(self, **kwargs) -> bool:
        self.received = kwargs
        return True


def _tokens(expires_at: datetime | None = None) -> Mock:
    tokens = Mock(spec=TokenIssuer)
    tokens.validate.return_value = TokenPayload(
        user_id=_USER_ID,
        expires_at=expires_at or _FAR_FUTURE,
    )
    return tokens


def _conversation(factory: Callable[[], object]) -> Provider:
    class ConversationProvider(Provider):
        @provide(scope=Scope.REQUEST)
        def conversations(self) -> Conversation:
            return cast(Conversation, factory())

    return ConversationProvider()


def _app(conversation: Provider, tokens: TokenIssuer | None = None) -> FastAPI:
    token_issuer = tokens or _tokens()

    class Dependencies(Provider):
        @provide(scope=Scope.APP)
        def cookies(self) -> AuthCookieSettings:
            settings = Mock(spec=AuthCookieSettings)
            settings.access_token_name = "access"
            return settings

        @provide(scope=Scope.APP)
        def tokens(self) -> TokenIssuer:
            return token_issuer

        @provide(scope=Scope.APP)
        def env(self) -> EnvSettings:
            return EnvSettings(frontend_base_url=_ORIGIN)

        @provide(scope=Scope.REQUEST)
        def exporter(self) -> SpotifyExport:
            return Mock(spec=SpotifyExport)

    feature = Feature(
        name="session",
        sockets=[session_socket],
        errors=SESSION_ERRORS,
        providers=[Dependencies(), conversation],
    )
    return Composition(features=[feature], prefix="/api/v1").build(FastAPI())


async def _frames_until_stream_ends(
    app: FastAPI, method: str, params: dict[str, Any], **client: Any
) -> list[dict[str, Any]]:
    async with (
        app.router.lifespan_context(app),
        RpcTestClient(app, _PATH, headers=client.get("headers", _HEADERS)) as rpc,
    ):
        opened = await rpc.request(f"{method}.open", params)
        frames = []
        while True:
            name, frame = await rpc.next_notification(timeout_seconds=5)
            assert name == method
            assert frame["streamId"] == opened["streamId"]
            frames.append(frame)
            if "complete" in frame:
                return frames


def test_event_union_has_discriminated_model_members() -> None:
    event_classes = get_args(get_args(SessionStreamEvent.__value__)[0])
    assert all("type" in cls.model_fields for cls in event_classes)
    assert "type" not in PlaylistPayload.model_fields
    assert "type" not in SessionSnapshotPayload.model_fields


def test_send_message_streams_events_for_the_authenticated_user() -> None:
    service = _ConversationStub()
    app = _app(_conversation(lambda: service))

    frames = asyncio.run(
        _frames_until_stream_ends(
            app,
            "session.send_message",
            {"sessionId": str(_SESSION_ID), "content": "Hallo", "modelId": "m"},
        )
    )

    assert [frame.get("payload") for frame in frames] == [
        {
            "type": "message.assistant_chunk",
            "messageId": str(UUID(int=5)),
            "chunk": "Hallo",
        },
        None,
    ]
    assert frames[-1]["complete"] is True
    assert service.received is not None
    assert service.received["session_id"] == _SESSION_ID
    assert service.received["user_id"] == _USER_ID
    assert service.received["content"] == "Hallo"
    assert service.received["model_id"] == "m"


def test_invalid_params_are_rejected_before_the_stream_opens() -> None:
    app = _app(_conversation(_ConversationStub))

    async def open_invalid() -> None:
        async with (
            app.router.lifespan_context(app),
            RpcTestClient(app, _PATH, headers=_HEADERS) as rpc,
        ):
            await rpc.request(
                "session.send_message.open",
                {"sessionId": str(_SESSION_ID), "content": ""},
            )

    with pytest.raises(RpcTestError) as error:
        asyncio.run(open_invalid())

    assert error.value.code == "invalid_params"


@pytest.mark.parametrize(
    ("headers", "tokens", "rejection"),
    [
        ({"origin": _ORIGIN}, None, RpcRejection.UNAUTHORIZED),
        ({"cookie": "access=token"}, None, RpcRejection.FORBIDDEN),
        (
            {"origin": "https://evil.test", "cookie": "access=token"},
            None,
            RpcRejection.FORBIDDEN,
        ),
        (
            _HEADERS,
            Mock(spec=TokenIssuer, validate=Mock(side_effect=SessionExpiredError)),
            RpcRejection.UNAUTHORIZED,
        ),
        (_HEADERS, _tokens(expires_at=_FAR_PAST), RpcRejection.UNAUTHORIZED),
    ],
    ids=[
        "missing-cookie",
        "missing-origin",
        "foreign-origin",
        "expired-cookie",
        "expired-at-handshake",
    ],
)
def test_handshakes_without_valid_credentials_are_rejected(
    headers, tokens, rejection
) -> None:
    app = _app(_conversation(_ConversationStub), tokens)

    async def connect() -> RpcRejection:
        async with (
            asyncio.timeout(5),
            app.router.lifespan_context(app),
            RpcTestClient(app, _PATH, headers=headers) as rpc,
        ):
            await rpc.socket.wait_handshake()
            assert not rpc.socket.accepted
            assert rpc.socket.rejection is not None
            return rpc.socket.rejection[0]

    assert asyncio.run(connect()) == rejection


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (SessionNotFoundError("missing"), "session_not_found"),
        (PendingToolCallsError("pending"), "pending_tool_calls"),
        (PlaylistTrackLimitExceededError(), "playlist_track_limit_exceeded"),
        (PlaylistTrackNotFoundError(), "playlist_track_not_found"),
    ],
)
def test_declared_errors_end_the_stream_with_their_problem(error, code) -> None:
    class Failing:
        async def send_message(self, **kwargs) -> AsyncIterator:
            raise error
            yield

    app = _app(_conversation(Failing))

    frames = asyncio.run(
        _frames_until_stream_ends(
            app,
            "session.send_message",
            {"sessionId": str(_SESSION_ID), "content": "Hallo"},
        )
    )

    assert frames[-1]["complete"] is False
    assert frames[-1]["error"]["data"]["problem"]["code"] == code


@pytest.mark.parametrize(
    "error", [RuntimeError("sensitive detail"), EmptyPlaylistError("sensitive detail")]
)
def test_undeclared_errors_end_the_stream_without_their_details(error) -> None:
    class Failing:
        async def send_message(self, **kwargs) -> AsyncIterator:
            raise error
            yield

    app = _app(_conversation(Failing))

    frames = asyncio.run(
        _frames_until_stream_ends(
            app,
            "session.send_message",
            {"sessionId": str(_SESSION_ID), "content": "Hallo"},
        )
    )

    assert frames[-1]["complete"] is False
    assert frames[-1]["error"]["code"] == -32603
    assert frames[-1]["error"]["data"]["code"] == "internal_error"
    assert "problem" not in frames[-1]["error"]["data"]
    assert "sensitive detail" not in str(frames[-1]["error"])


def test_cancelling_the_stream_closes_runner_and_awaits_title_task() -> None:
    session = Session.create(title="", owner_id=_USER_ID)
    repository = Mock(spec=SessionRepository)
    repository.get_by_id.return_value = session
    repository.save.return_value = session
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
    app = _app(
        _conversation(
            lambda: Conversation(
                session_repository=repository,
                runner=runner,
                active_runs=ActiveRuns(),
                message_attachment_store=Mock(spec=MessageAttachmentStore),
                title_generator=title_generator,
            )
        )
    )

    async def run() -> dict[str, Any]:
        async with (
            app.router.lifespan_context(app),
            RpcTestClient(app, _PATH, headers=_HEADERS) as rpc,
        ):
            opened = await rpc.request(
                "session.send_message.open",
                {"sessionId": str(session.id), "content": "Hallo"},
            )
            _, frame = await rpc.next_notification(timeout_seconds=5)
            await rpc.request("session.send_message.cancel", opened)
            async with asyncio.timeout(5):
                while len(closed) < 2:
                    await asyncio.sleep(0.01)
            return frame

    frame = asyncio.run(run())

    assert frame["payload"]["type"] == "message.assistant_started"
    assert sorted(closed) == ["runner", "title"]


def test_stream_owns_its_dependency_scope_until_the_stream_ends() -> None:
    lifecycle: list[str] = []

    class Streaming:
        async def send_message(self, **kwargs) -> AsyncIterator:
            try:
                yield AssistantMessageChunk(message_id=UUID(int=5), chunk="Hallo")
            finally:
                lifecycle.append("stream_closed")

    class Scoped(Provider):
        @provide(scope=Scope.REQUEST)
        async def conversation(self) -> AsyncIterator[Conversation]:
            lifecycle.append("scope_opened")
            try:
                yield cast(Conversation, Streaming())
            finally:
                lifecycle.append("scope_closed")

    app = _app(Scoped())

    frames = asyncio.run(
        _frames_until_stream_ends(
            app,
            "session.send_message",
            {"sessionId": str(_SESSION_ID), "content": "Hallo"},
        )
    )

    assert frames[-1]["complete"] is True
    assert lifecycle == ["scope_opened", "stream_closed", "scope_closed"]


def test_send_message_maps_attachments_for_the_service() -> None:
    service = _ConversationStub()
    app = _app(_conversation(lambda: service))

    asyncio.run(
        _frames_until_stream_ends(
            app,
            "session.send_message",
            {
                "sessionId": str(_SESSION_ID),
                "content": "Hallo",
                "attachments": [
                    {
                        "kind": "spotify-artist",
                        "externalId": "artist-1",
                        "title": "Artist 1",
                    }
                ],
            },
        )
    )

    assert service.received is not None
    assert [item.external_id for item in service.received["attachments"]] == [
        "artist-1"
    ]
    assert service.received["image_attachments"] == []


def test_complete_onboarding_passes_the_model_to_the_service() -> None:
    received: dict[str, Any] = {}

    class Onboarding:
        async def complete_onboarding(self, **kwargs) -> AsyncIterator:
            received.update(kwargs)
            return
            yield

    app = _app(_conversation(Onboarding))

    frames = asyncio.run(
        _frames_until_stream_ends(
            app,
            "session.complete_onboarding",
            {"sessionId": str(_SESSION_ID), "modelId": "gpt-6-terra-US"},
        )
    )

    assert frames == [{"streamId": frames[0]["streamId"], "complete": True}]
    assert received == {
        "session_id": _SESSION_ID,
        "user_id": _USER_ID,
        "model_id": "gpt-6-terra-US",
    }


def test_the_socket_closes_when_the_access_cookie_expires(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = _app(_conversation(_ConversationStub), _tokens(expires_at=_FAR_FUTURE))

    async def connect() -> str:
        async with (
            app.router.lifespan_context(app),
            RpcTestClient(app, _PATH, headers=_HEADERS) as rpc,
        ):
            async with asyncio.timeout(5):
                await rpc.socket.wait_handshake()
            assert rpc.socket.accepted
            loop = asyncio.get_running_loop()
            clock = loop.time
            advance = (_FAR_FUTURE - _FAR_PAST).total_seconds()
            monkeypatch.setattr(loop, "time", lambda: clock() + advance)
            async with asyncio.timeout(5):
                close = await rpc.closed()
            assert close is not None
            return close[1]

    assert asyncio.run(connect()) == "credentials_expired"


@pytest.mark.parametrize(
    ("method", "command"),
    [
        ("session.stop_run", RunCommand.STOP),
        ("session.pause_run", RunCommand.PAUSE),
        ("session.resume_run", RunCommand.RESUME),
    ],
)
def test_run_controls_send_their_command_for_the_authenticated_user(
    method: str, command: RunCommand
) -> None:
    service = _ConversationStub()
    app = _app(_conversation(lambda: service))

    async def call() -> Any:
        async with (
            app.router.lifespan_context(app),
            RpcTestClient(app, _PATH, headers=_HEADERS) as rpc,
        ):
            return await rpc.request(method, {"sessionId": str(_SESSION_ID)})

    result = asyncio.run(call())

    assert result is None
    assert service.received == {
        "session_id": _SESSION_ID,
        "user_id": _USER_ID,
        "command": command,
    }


def test_stop_run_reaches_the_turn_streaming_on_the_same_socket() -> None:
    session = Session.create(title="Deck", owner_id=_USER_ID)
    repository = Mock(spec=SessionRepository)
    repository.get_by_id.return_value = session
    repository.save.return_value = session
    runner = Mock(spec=Runner)
    received: list[RunCommand] = []

    async def runner_events(*, run, **kwargs):
        yield RunnerAssistantMessageChunk(chunk="Moment")
        async for command in run.commands():
            received.append(command)
            break
        yield RunnerCancelled()

    runner.run.side_effect = runner_events
    active_runs = ActiveRuns()
    tokens = _tokens()
    app = _app(
        _conversation(
            lambda: Conversation(
                session_repository=repository,
                runner=runner,
                active_runs=active_runs,
                message_attachment_store=Mock(spec=MessageAttachmentStore),
                title_generator=Mock(spec=TitleGenerator),
            )
        ),
        tokens,
    )

    async def stop_while_streaming() -> list[dict[str, Any]]:
        async with (
            app.router.lifespan_context(app),
            RpcTestClient(app, _PATH, headers=_HEADERS) as rpc,
        ):
            await rpc.request(
                "session.send_message.open",
                {"sessionId": str(session.id), "content": "Hallo"},
            )
            frames = [(await rpc.next_notification(timeout_seconds=5))[1]]
            await rpc.request("session.stop_run", {"sessionId": str(session.id)})
            while "complete" not in frames[-1]:
                frames.append((await rpc.next_notification(timeout_seconds=5))[1])
            return frames

    frames = asyncio.run(stop_while_streaming())

    tokens.validate.assert_called_once()
    assert received == [RunCommand.STOP]
    assert frames[-2]["payload"]["type"] == "message.assistant_cancelled"
    assert frames[-1]["complete"] is True
