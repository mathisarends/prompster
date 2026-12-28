from collections.abc import AsyncGenerator, Sequence

from backend.features.session.application import (
    RunCommand,
    RunFailure,
    RunFeed,
    RunInbox,
    RunKey,
    RunSignal,
    RunUpdate,
)
from backend.shared.streams import StreamEntry, Streams

_MAX_UPDATES_PER_RUN = 20_000
_MAX_COMMANDS_PER_RUN = 64
_MAX_NOTIFICATIONS = 16
_KEEP_A_FINISHED_RUN_SECONDS = 600
_KEEP_AN_UNFINISHED_RUN_SECONDS = 86_400
_WAIT_SECONDS = 15.0
_QUEUED_RUNS = "session-runs:queued"


class StreamRunFeed(RunFeed):
    def __init__(self, streams: Streams) -> None:
        self._streams = streams

    async def publish(self, key: RunKey, payload: str) -> None:
        await self._streams.append(
            _updates_of(key),
            {"payload": payload},
            max_entries=_MAX_UPDATES_PER_RUN,
            keep_seconds=_KEEP_AN_UNFINISHED_RUN_SECONDS,
        )

    async def close(self, key: RunKey, *, failure: RunFailure | None = None) -> None:
        fields = {"closed": "1"}
        if failure is not None:
            fields |= {"error": failure.error, "message": failure.message}
        await self._streams.append(
            _updates_of(key),
            fields,
            max_entries=_MAX_UPDATES_PER_RUN,
            keep_seconds=_KEEP_A_FINISHED_RUN_SECONDS,
        )

    async def read(
        self, key: RunKey, *, after: str | None, wait_seconds: float
    ) -> Sequence[RunUpdate]:
        entries = await self._streams.read(
            _updates_of(key), after=after, wait_seconds=wait_seconds
        )
        return [_to_update(entry) for entry in entries]


class StreamRunInbox(RunInbox):
    def __init__(self, streams: Streams) -> None:
        self._streams = streams

    async def send(self, key: RunKey, command: RunCommand) -> None:
        await self._streams.append(
            _commands_of(key),
            {"command": command.value},
            max_entries=_MAX_COMMANDS_PER_RUN,
            keep_seconds=_KEEP_AN_UNFINISHED_RUN_SECONDS,
        )

    async def commands(self, key: RunKey) -> AsyncGenerator[RunCommand]:
        cursor: str | None = None
        while True:
            entries = await self._streams.read(
                _commands_of(key), after=cursor, wait_seconds=_WAIT_SECONDS
            )
            for entry in entries:
                cursor = entry.cursor
                yield RunCommand(entry.fields["command"])


class StreamRunSignal(RunSignal):
    def __init__(self, streams: Streams) -> None:
        self._streams = streams

    async def notify(self) -> None:
        await self._streams.append(
            _QUEUED_RUNS,
            {"queued": "1"},
            max_entries=_MAX_NOTIFICATIONS,
            keep_seconds=_KEEP_AN_UNFINISHED_RUN_SECONDS,
        )

    async def notifications(self) -> AsyncGenerator[None]:
        cursor: str | None = None
        while True:
            entries = await self._streams.read(
                _QUEUED_RUNS, after=cursor, wait_seconds=_WAIT_SECONDS
            )
            if entries:
                cursor = entries[-1].cursor
                yield


def _updates_of(key: RunKey) -> str:
    return f"session:{key.session_id}:run:{key.run_id}:updates"


def _commands_of(key: RunKey) -> str:
    return f"session:{key.session_id}:run:{key.run_id}:commands"


def _to_update(entry: StreamEntry) -> RunUpdate:
    fields = entry.fields
    if "closed" not in fields:
        return RunUpdate(cursor=entry.cursor, payload=fields["payload"])
    failure = (
        RunFailure(error=fields["error"], message=fields["message"])
        if "error" in fields
        else None
    )
    return RunUpdate(cursor=entry.cursor, closed=True, failure=failure)
