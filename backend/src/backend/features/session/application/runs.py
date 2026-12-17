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
    def __init__(self, session_id: UUID) -> None:
        self.session_id = session_id
        self._inbox: asyncio.Queue[RunCommand] = asyncio.Queue()

    def send(self, command: RunCommand) -> None:
        self._inbox.put_nowait(command)

    async def commands(self) -> AsyncGenerator[RunCommand]:
        while True:
            yield await self._inbox.get()


class ActiveRuns:
    def __init__(self) -> None:
        self._run_by_session_id: dict[UUID, ActiveRun] = {}

    @contextmanager
    def claim(self, *, session_id: UUID) -> Generator[ActiveRun]:
        if session_id in self._run_by_session_id:
            raise RunInProgressError(f"Session {session_id} is already running.")
        run = ActiveRun(session_id)
        self._run_by_session_id[session_id] = run
        try:
            yield run
        finally:
            del self._run_by_session_id[session_id]

    def send_if_running(self, *, session_id: UUID, command: RunCommand) -> bool:
        run: ActiveRun | None = self._run_by_session_id.get(session_id)
        if run is None:
            return False
        run.send(command)
        return True
