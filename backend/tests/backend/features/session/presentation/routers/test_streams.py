import asyncio
from collections.abc import AsyncIterator, Callable
from datetime import UTC, datetime
from typing import Any, cast, get_args
from unittest.mock import Mock
from uuid import UUID

import pytest
from dishka import Provider, Scope, provide
from fastapi import FastAPI
from fastapi_canon import Application, Feature
from fastapi_canon.testing import WebSocketTestClient, running
from fastapi_canon.websockets.testing import CallFailed, HandshakeRejected

from backend.env import EnvSettings
from backend.features.auth.presentation import AuthCookieSettings
from backend.features.session.application import (
    AssistantMessageChunk,
    RunCommand,
    RunInterruptedError,
    SpotifyExport,
    Turns,
)
from backend.features.session.domain import (
    EmptyPlaylistError,
    PendingToolCallsError,
    PlaylistTrackLimitExceededError,
    PlaylistTrackNotFoundError,
    SessionNotFoundError,
)
from backend.features.session.presentation import streams_router
from backend.features.session.presentation.event_stream import encode_session_event
from backend.features.session.presentation.schemas.streams.events import (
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
_CHUNK = encode_session_event(
    AssistantMessageChunk(message_id=UUID(int=5), chunk="Hallo")
)


class _TurnsStub:
    def __init__(self) -> None:
        self.received: dict[str, Any] | None = None

    async def send_message(self, **kwargs) -> AsyncIterator[str]:
        self.received = kwargs
        yield _CHUNK

    async def watch(self, **kwargs) -> AsyncIterator[str]:
        self.received = kwargs
        yield _CHUNK

    async def control(self, **kwargs) -> bool:
        self.received = kwargs
        return True


def _tokens(expires_at: datetime | None = None) -> Mock:
    tokens = Mock(spec=TokenIssuer)
    tokens.validate.return_value = TokenPayload(
        user_id=_USER_ID,
        expires_at=expires_at or _FAR_FUTURE,
    )
    return tokens


def _turns(factory: Callable[[], object]) -> Provider:
    class TurnsProvider(Provider):
        @provide(scope=Scope.REQUEST)
        def turns(self) -> Turns:
            return cast(Turns, factory())

    return TurnsProvider()


def _app(turns: Provider, tokens: TokenIssuer | None = None) -> FastAPI:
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
        routers=[streams_router],
        providers=[Dependencies(), turns],
    )
    return Application(features=[feature], prefix="/api/v1").build(FastAPI())


async def _stream_events(
    app: FastAPI, name: str, params: dict[str, Any]
) -> list[dict[str, Any]]:
    async with (
        asyncio.timeout(5),
        running(app),
        WebSocketTestClient(app, _PATH, headers=_HEADERS) as rpc,
        rpc.stream(name, params) as events,
    ):
        return [event async for event in events]


def test_event_union_has_discriminated_model_members() -> None:
    event_classes = get_args(get_args(SessionStreamEvent.__value__)[0])
    assert all("type" in cls.model_fields for cls in event_classes)
    assert "type" not in PlaylistPayload.model_fields
    assert "type" not in SessionSnapshotPayload.model_fields


def test_send_message_streams_events_for_the_authenticated_user() -> None:
    service = _TurnsStub()
    app = _app(_turns(lambda: service))

    events = asyncio.run(
        _stream_events(
            app,
            "session.send_message",
            {"sessionId": str(_SESSION_ID), "content": "Hallo", "modelId": "m"},
        )
    )

    assert events == [
        {
            "type": "message.assistant_chunk",
            "messageId": str(UUID(int=5)),
            "chunk": "Hallo",
        }
    ]
    assert service.received is not None
    assert service.received["session_id"] == _SESSION_ID
    assert service.received["user_id"] == _USER_ID
    assert service.received["content"] == "Hallo"
    assert service.received["model_id"] == "m"


def test_invalid_params_are_rejected_before_the_stream_opens() -> None:
    app = _app(_turns(_TurnsStub))

    async def open_invalid() -> None:
        async with (
            running(app),
            WebSocketTestClient(app, _PATH, headers=_HEADERS) as rpc,
        ):
            await rpc.request(
                "session.send_message.open",
                {"sessionId": str(_SESSION_ID), "content": ""},
            )

    with pytest.raises(CallFailed) as error:
        asyncio.run(open_invalid())

    assert error.value.code == "validation_error"


@pytest.mark.parametrize(
    ("headers", "tokens", "status", "code"),
    [
        ({"origin": _ORIGIN}, None, 401, "authentication_required"),
        ({"cookie": "access=token"}, None, 403, "forbidden_origin"),
        (
            {"origin": "https://evil.test", "cookie": "access=token"},
            None,
            403,
            "forbidden_origin",
        ),
        (
            _HEADERS,
            Mock(spec=TokenIssuer, validate=Mock(side_effect=SessionExpiredError)),
            401,
            "authentication_required",
        ),
        (_HEADERS, _tokens(expires_at=_FAR_PAST), 401, "authentication_required"),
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
    headers, tokens, status, code
) -> None:
    app = _app(_turns(_TurnsStub), tokens)

    async def connect() -> None:
        async with (
            asyncio.timeout(5),
            running(app),
            WebSocketTestClient(app, _PATH, headers=headers),
        ):
            pass

    with pytest.raises(HandshakeRejected) as rejected:
        asyncio.run(connect())

    assert rejected.value.status_code == status
    assert rejected.value.problem is not None
    assert rejected.value.problem.code == code


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (SessionNotFoundError("missing"), "session_not_found"),
        (PendingToolCallsError("pending"), "pending_tool_calls"),
        (PlaylistTrackLimitExceededError(), "playlist_track_limit_exceeded"),
        (PlaylistTrackNotFoundError(), "playlist_track_not_found"),
        (RunInterruptedError("worker stopped"), "session_run_interrupted"),
    ],
)
def test_declared_errors_end_the_stream_with_their_problem(error, code) -> None:
    class Failing:
        async def send_message(self, **kwargs) -> AsyncIterator:
            raise error
            yield

    app = _app(_turns(Failing))

    with pytest.raises(CallFailed) as failed:
        asyncio.run(
            _stream_events(
                app,
                "session.send_message",
                {"sessionId": str(_SESSION_ID), "content": "Hallo"},
            )
        )

    assert failed.value.problem is not None
    assert failed.value.problem.code == code


@pytest.mark.parametrize(
    "error", [RuntimeError("sensitive detail"), EmptyPlaylistError("sensitive detail")]
)
def test_undeclared_errors_end_the_stream_without_their_details(error) -> None:
    class Failing:
        async def send_message(self, **kwargs) -> AsyncIterator:
            raise error
            yield

    app = _app(_turns(Failing))

    with pytest.raises(CallFailed) as failed:
        asyncio.run(
            _stream_events(
                app,
                "session.send_message",
                {"sessionId": str(_SESSION_ID), "content": "Hallo"},
            )
        )

    assert failed.value.numeric_code == -32603
    assert failed.value.code == "internal_error"
    assert failed.value.problem is None
    assert "sensitive detail" not in str(vars(failed.value))


def test_stream_owns_its_dependency_scope_until_the_stream_ends() -> None:
    lifecycle: list[str] = []

    class Streaming:
        async def send_message(self, **kwargs) -> AsyncIterator[str]:
            try:
                yield _CHUNK
            finally:
                lifecycle.append("stream_closed")

    class Scoped(Provider):
        @provide(scope=Scope.REQUEST)
        async def turns(self) -> AsyncIterator[Turns]:
            lifecycle.append("scope_opened")
            try:
                yield cast(Turns, Streaming())
            finally:
                lifecycle.append("scope_closed")

    app = _app(Scoped())

    events = asyncio.run(
        _stream_events(
            app,
            "session.send_message",
            {"sessionId": str(_SESSION_ID), "content": "Hallo"},
        )
    )

    assert [event["chunk"] for event in events] == ["Hallo"]
    assert lifecycle == ["scope_opened", "stream_closed", "scope_closed"]


def test_send_message_maps_attachments_for_the_service() -> None:
    service = _TurnsStub()
    app = _app(_turns(lambda: service))

    asyncio.run(
        _stream_events(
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

    app = _app(_turns(Onboarding))

    events = asyncio.run(
        _stream_events(
            app,
            "session.complete_onboarding",
            {"sessionId": str(_SESSION_ID), "modelId": "gpt-6-terra-US"},
        )
    )

    assert events == []
    assert received == {
        "session_id": _SESSION_ID,
        "user_id": _USER_ID,
        "model_id": "gpt-6-terra-US",
    }


def test_the_socket_closes_when_the_access_cookie_expires(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = _app(_turns(_TurnsStub), _tokens(expires_at=_FAR_FUTURE))

    async def connect() -> str:
        async with (
            running(app),
            WebSocketTestClient(app, _PATH, headers=_HEADERS) as rpc,
        ):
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
    service = _TurnsStub()
    app = _app(_turns(lambda: service))

    async def call() -> Any:
        async with (
            running(app),
            WebSocketTestClient(app, _PATH, headers=_HEADERS) as rpc,
        ):
            return await rpc.request(method, {"sessionId": str(_SESSION_ID)})

    result = asyncio.run(call())

    assert result is None
    assert service.received == {
        "session_id": _SESSION_ID,
        "user_id": _USER_ID,
        "command": command,
    }


def test_watch_run_streams_the_turn_of_the_authenticated_user() -> None:
    service = _TurnsStub()
    app = _app(_turns(lambda: service))
    run_id = UUID(int=8)

    events = asyncio.run(
        _stream_events(
            app,
            "session.watch_run",
            {"sessionId": str(_SESSION_ID), "runId": str(run_id)},
        )
    )

    assert [event["chunk"] for event in events] == ["Hallo"]
    assert service.received == {
        "session_id": _SESSION_ID,
        "user_id": _USER_ID,
        "run_id": run_id,
    }
