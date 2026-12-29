import asyncio
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any, cast, get_args
from unittest.mock import Mock
from uuid import UUID

import pytest
from canon import Application
from canon.errors import Failure
from canon.integrations.ws.testing import WebSocketClient
from canon.testing import instance
from dishka import Provider, Scope, provide
from fastapi.testclient import TestClient
from starlette.testclient import WebSocketDenialResponse

from backend.app import create_app
from backend.env import EnvSettings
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
from backend.features.session.presentation import SessionStreams
from backend.features.session.presentation.streams.events import (
    PlaylistPayload,
    SessionSnapshotPayload,
    SessionStreamEvent,
)
from backend.features.session.presentation.streams.stream import encode_session_event
from backend.presentation.authentication import AuthCookieSettings, CookieIdentity
from backend.shared.authentication import (
    SessionExpiredError,
    TokenIssuer,
    TokenPayload,
)

_USER_ID = UUID(int=3)
_SESSION_ID = UUID(int=2)
_ORIGIN = EnvSettings().frontend_base_url
_PATH = "/api/v1/sessions/rpc"
_HEADERS = {"origin": _ORIGIN, "cookie": "access=token"}
_FAR_FUTURE = datetime(2100, 1, 1, tzinfo=UTC)
_FAR_PAST = datetime(2000, 1, 1, tzinfo=UTC)
_CHUNK = encode_session_event(
    AssistantMessageChunk(message_id=UUID(int=5), chunk="Hallo")
)


async def _events(*updates: str) -> AsyncIterator[str]:
    for update in updates:
        yield update


class _TurnsStub:
    def __init__(self) -> None:
        self.received: dict[str, Any] | None = None

    async def send_message(self, **kwargs) -> AsyncIterator[str]:
        self.received = kwargs
        return _events(_CHUNK)

    async def watch(self, **kwargs) -> AsyncIterator[str]:
        self.received = kwargs
        return _events(_CHUNK)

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
    return instance(Turns, cast(Turns, factory()))


def _app(turns: Provider, tokens: TokenIssuer | None = None) -> Application:
    settings = Mock(spec=AuthCookieSettings)
    settings.access_token_name = "access"
    return Application(
        SessionStreams,
        instance(CookieIdentity, CookieIdentity(settings, tokens or _tokens())),
        instance(SpotifyExport, Mock(spec=SpotifyExport)),
        turns,
    )


@contextmanager
def _connection(app: Application) -> Iterator[WebSocketClient]:
    with (
        TestClient(create_app(app)) as client,
        client.websocket_connect(_PATH, headers=_HEADERS) as socket,
    ):
        yield WebSocketClient(app, socket)


def _message_events(app: Application, message: dict[str, Any]) -> list[dict[str, Any]]:
    with _connection(app) as rpc:
        return [
            event.model_dump(mode="json", by_alias=True)
            for event in rpc.stream(SessionStreams.send_message, message=message)
        ]


def test_event_union_has_discriminated_model_members() -> None:
    event_classes = get_args(get_args(SessionStreamEvent.__value__)[0])
    assert all("type" in cls.model_fields for cls in event_classes)
    assert "type" not in PlaylistPayload.model_fields
    assert "type" not in SessionSnapshotPayload.model_fields


def test_send_message_streams_events_for_the_authenticated_user() -> None:
    service = _TurnsStub()
    app = _app(_turns(lambda: service))

    events = _message_events(
        app, {"sessionId": str(_SESSION_ID), "content": "Hallo", "modelId": "m"}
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

    with pytest.raises(Failure) as error:
        _message_events(app, {"sessionId": str(_SESSION_ID), "content": ""})

    assert error.value.problem.code == "invalid_argument"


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

    with (
        TestClient(create_app(app)) as client,
        pytest.raises(WebSocketDenialResponse) as rejected,
        client.websocket_connect(_PATH, headers=headers),
    ):
        pytest.fail("The handshake should have failed")

    assert rejected.value.status_code == status
    assert rejected.value.json()["code"] == code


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

    app = _app(_turns(Failing))

    with pytest.raises(Failure) as failed:
        _message_events(app, {"sessionId": str(_SESSION_ID), "content": "Hallo"})

    assert failed.value.problem is not None
    assert failed.value.problem.code == code


@pytest.mark.parametrize(
    "error", [RuntimeError("sensitive detail"), EmptyPlaylistError("sensitive detail")]
)
def test_unexpected_admission_errors_are_sanitized_before_the_stream_opens(
    error,
) -> None:
    class Failing:
        async def send_message(self, **kwargs) -> AsyncIterator:
            raise error

    app = _app(_turns(Failing))

    with (
        TestClient(create_app(app)) as client,
        client.websocket_connect(_PATH, headers=_HEADERS) as socket,
    ):
        socket.send_json(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "session.send_message",
                "params": {
                    "message": {"sessionId": str(_SESSION_ID), "content": "Hallo"}
                },
            }
        )
        failed = socket.receive_json()["error"]

    assert failed["code"] == -32603
    assert failed["data"]["code"] == "internal_error"
    assert "sensitive detail" not in str(failed)


def test_stream_closes_before_its_connection_scope() -> None:
    lifecycle: list[str] = []

    class Streaming:
        async def send_message(self, **kwargs) -> AsyncIterator[str]:
            return self.events()

        async def events(self) -> AsyncIterator[str]:
            try:
                yield _CHUNK
            finally:
                lifecycle.append("stream_closed")

    class Scoped(Provider):
        @provide(scope=Scope.SESSION)
        async def turns(self) -> AsyncIterator[Turns]:
            lifecycle.append("scope_opened")
            try:
                yield cast(Turns, Streaming())
            finally:
                lifecycle.append("scope_closed")

    app = _app(Scoped())

    events = _message_events(app, {"sessionId": str(_SESSION_ID), "content": "Hallo"})

    assert [event["chunk"] for event in events] == ["Hallo"]
    assert lifecycle == ["scope_opened", "stream_closed", "scope_closed"]


def test_cancelling_a_stream_releases_it_but_keeps_the_socket_usable() -> None:
    closed = asyncio.Event()

    class Streaming(_TurnsStub):
        async def send_message(self, **kwargs) -> AsyncIterator[str]:
            return self.events()

        async def events(self) -> AsyncIterator[str]:
            try:
                yield _CHUNK
                await asyncio.Event().wait()
            finally:
                closed.set()

    service = Streaming()
    app = _app(_turns(lambda: service))
    with (
        TestClient(create_app(app)) as client,
        client.websocket_connect(_PATH, headers=_HEADERS) as socket,
    ):
        socket.send_json(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "session.send_message",
                "params": {"message": {"sessionId": str(_SESSION_ID), "content": "Hi"}},
            }
        )
        assert socket.receive_json() == {
            "jsonrpc": "2.0",
            "method": "$/open",
            "params": {"id": 1},
        }
        event = socket.receive_json()
        assert event["method"] == "$/event"
        assert event["params"]["id"] == 1
        socket.send_json(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "session.pause_run",
                "params": {"session_id": str(_SESSION_ID)},
            }
        )
        assert socket.receive_json() == {"jsonrpc": "2.0", "id": 2, "result": None}
        assert not closed.is_set()
        socket.send_json({"jsonrpc": "2.0", "method": "$/cancel", "params": {"id": 1}})
        assert client.portal is not None
        client.portal.call(asyncio.wait_for, closed.wait(), 2)
        WebSocketClient(app, socket).call(
            SessionStreams.resume_run, session_id=_SESSION_ID
        )
        assert service.received is not None
        assert service.received["command"] == RunCommand.RESUME


def test_overlapping_connections_keep_distinct_cookie_identities() -> None:
    tokens = _tokens()
    other_id = UUID(int=4)
    tokens.validate.side_effect = [
        TokenPayload(user_id=user_id, expires_at=_FAR_FUTURE)
        for user_id in (_USER_ID, other_id)
    ]
    service = _TurnsStub()
    app = _app(_turns(lambda: service), tokens)
    with (
        TestClient(create_app(app)) as client,
        client.websocket_connect(_PATH, headers=_HEADERS) as first,
        client.websocket_connect(
            _PATH, headers={**_HEADERS, "cookie": "access=other"}
        ) as second,
    ):
        one = WebSocketClient(app, first)
        two = WebSocketClient(app, second)
        for rpc, expected in ((one, _USER_ID), (two, other_id), (one, _USER_ID)):
            rpc.call(SessionStreams.stop_run, session_id=_SESSION_ID)
            assert service.received is not None
            assert service.received["user_id"] == expected
    assert tokens.validate.call_count == 2


def test_send_message_maps_attachments_for_the_service() -> None:
    service = _TurnsStub()
    app = _app(_turns(lambda: service))

    _message_events(
        app,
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
            return _events()

    app = _app(_turns(Onboarding))

    with _connection(app) as rpc:
        events = list(
            rpc.stream(
                SessionStreams.complete_onboarding,
                session_id=_SESSION_ID,
                model_id="gpt-6-terra-US",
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

    with (
        TestClient(create_app(app)) as client,
        client.websocket_connect(_PATH, headers=_HEADERS) as socket,
    ):
        assert client.portal is not None
        loop = client.portal.call(asyncio.get_running_loop)
        clock = loop.time
        advance = (_FAR_FUTURE - _FAR_PAST).total_seconds()
        monkeypatch.setattr(loop, "time", lambda: clock() + advance)
        close = socket.receive()

    assert close["code"] == 4401
    assert close["reason"] == "credentials_expired"


@pytest.mark.parametrize(
    ("method", "command"),
    [
        (SessionStreams.stop_run, RunCommand.STOP),
        (SessionStreams.pause_run, RunCommand.PAUSE),
        (SessionStreams.resume_run, RunCommand.RESUME),
    ],
)
def test_run_controls_send_their_command_for_the_authenticated_user(
    method: Callable, command: RunCommand
) -> None:
    service = _TurnsStub()
    app = _app(_turns(lambda: service))

    with _connection(app) as rpc:
        result = rpc.call(method, session_id=_SESSION_ID)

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

    with _connection(app) as rpc:
        events = list(
            rpc.stream(SessionStreams.watch_run, session_id=_SESSION_ID, run_id=run_id)
        )

    assert [event.chunk for event in events] == ["Hallo"]
    assert service.received == {
        "session_id": _SESSION_ID,
        "user_id": _USER_ID,
        "run_id": run_id,
    }
