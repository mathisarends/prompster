import asyncio
from collections.abc import AsyncGenerator, Generator
from contextlib import contextmanager
from enum import StrEnum
from uuid import UUID


class RunCommand(StrEnum):
    STOP = "stop"
    PAUSE = "pause"
    RESUME = "resume"


class RunInProgressError(Exception):
    pass


class ActiveRun:
    """A session's running turn: the inbox its runner takes commands from."""

    def __init__(self, session_id: UUID) -> None:
        self.session_id = session_id
        self._commands: asyncio.Queue[RunCommand] = asyncio.Queue()

    def send(self, command: RunCommand) -> None:
        self._commands.put_nowait(command)

    async def commands(self) -> AsyncGenerator[RunCommand]:
        while True:
            yield await self._commands.get()


class ActiveRuns:
    """The turns running in this process, at most one per session.

    A turn lives as long as the socket stream that started it, so commands sent
    over that socket always reach the process that runs the turn.
    """

    def __init__(self) -> None:
        self._runs: dict[UUID, ActiveRun] = {}

    @contextmanager
    def claim(self, *, session_id: UUID) -> Generator[ActiveRun]:
        if session_id in self._runs:
            raise RunInProgressError(f"Session {session_id} is already running.")
        run = ActiveRun(session_id)
        self._runs[session_id] = run
        try:
            yield run
        finally:
            del self._runs[session_id]

    def send(self, *, session_id: UUID, command: RunCommand) -> bool:
        """Hands ``command`` to the session's running turn; False when none runs."""
        run: ActiveRun | None = self._runs.get(session_id)
        if run is None:
            return False
        run.send(command)
        return True
