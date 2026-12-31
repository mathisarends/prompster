import asyncio
from collections.abc import AsyncGenerator, Sequence
from uuid import UUID

from backend.features.session.application import (
    ActiveRun,
    Run,
    RunCommand,
    RunFailure,
    RunFeed,
    RunInbox,
    RunInProgressError,
    RunKey,
    Runner,
    RunnerAssistantMessage,
    RunnerAssistantMessageChunk,
    RunnerCancelled,
    RunnerEvent,
    RunQueue,
    RunSignal,
    RunUpdate,
)
from backend.features.session.domain import Session


class InMemoryRunInbox(RunInbox):
    def __init__(self) -> None:
        self.sent: list[tuple[RunKey, RunCommand]] = []
        self._changed = asyncio.Condition()

    async def send(self, key: RunKey, command: RunCommand) -> None:
        async with self._changed:
            self.sent.append((key, command))
            self._changed.notify_all()

    async def commands(self, key: RunKey) -> AsyncGenerator[RunCommand]:
        delivered = 0
        while True:
            pending = await self._after(key, delivered)
            for command in pending:
                delivered += 1
                yield command

    async def _after(self, key: RunKey, delivered: int) -> list[RunCommand]:
        async with self._changed:
            await self._changed.wait_for(lambda: len(self._for(key)) > delivered)
            return self._for(key)[delivered:]

    def _for(self, key: RunKey) -> list[RunCommand]:
        return [command for sent_to, command in self.sent if sent_to == key]


class InMemoryRunQueue(RunQueue):
    def __init__(self, *runs: Run) -> None:
        self.queued = list(runs)
        self.claimed: list[Run] = []
        self.expired: list[Run] = []
        self.renewed: list[UUID] = []

    async def add(self, run: Run) -> None:
        if await self.find_for_session(run.session_id) is not None:
            raise RunInProgressError(f"Session {run.session_id} is already running.")
        self.queued.append(run)

    async def claim(self, *, lease_seconds: float) -> Run | None:
        if not self.queued:
            return None
        run = self.queued.pop(0)
        self.claimed.append(run)
        return run

    async def renew(self, run_id: UUID, *, lease_seconds: float) -> bool:
        self.renewed.append(run_id)
        return any(run.id == run_id for run in self.claimed)

    async def remove(self, run_id: UUID) -> bool:
        if not any(run.id == run_id for run in (*self.queued, *self.claimed)):
            return False
        self.queued = [run for run in self.queued if run.id != run_id]
        self.claimed = [run for run in self.claimed if run.id != run_id]
        return True

    async def remove_expired(self) -> Sequence[Run]:
        expired, self.expired = self.expired, []
        return expired

    async def find_for_session(self, session_id: UUID) -> Run | None:
        for run in (*self.queued, *self.claimed):
            if run.session_id == session_id:
                return run
        return None


class ScriptedRunner(Runner):
    def __init__(self, *events: RunnerEvent, error: Exception | None = None) -> None:
        self._events = events
        self._error = error
        self.closed = False

    async def run(
        self, *, session: Session, run: ActiveRun, model_id: str | None = None
    ) -> AsyncGenerator[RunnerEvent]:
        try:
            for event in self._events:
                yield event
            if self._error is not None:
                raise self._error
        finally:
            self.closed = True


class RunnerWaitingForStop(Runner):
    def __init__(self) -> None:
        self.received: list[RunCommand] = []
        self.may_finish = asyncio.Event()

    async def run(
        self, *, session: Session, run: ActiveRun, model_id: str | None = None
    ) -> AsyncGenerator[RunnerEvent]:
        yield RunnerAssistantMessageChunk(chunk="Hal")
        stopped = asyncio.create_task(self._wait_for_stop(run))
        finished = asyncio.create_task(self.may_finish.wait())
        try:
            await asyncio.wait({stopped, finished}, return_when=asyncio.FIRST_COMPLETED)
            if stopped.done():
                yield RunnerCancelled()
                return
            yield RunnerAssistantMessageChunk(chunk="lo")
            yield RunnerAssistantMessage(content="Hallo")
        finally:
            stopped.cancel()
            finished.cancel()

    async def _wait_for_stop(self, run: ActiveRun) -> None:
        async for command in run.commands():
            self.received.append(command)
            if command is RunCommand.STOP:
                return


class InMemoryRunFeed(RunFeed):
    def __init__(self, *, max_wait_seconds: float = 5.0) -> None:
        self._max_wait_seconds = max_wait_seconds
        self._updates: dict[RunKey, list[RunUpdate]] = {}
        self._changed = asyncio.Condition()

    async def publish(self, key: RunKey, payload: str) -> None:
        await self._append(key, payload=payload)

    async def close(self, key: RunKey, *, failure: RunFailure | None = None) -> None:
        await self._append(key, closed=True, failure=failure)

    async def read(
        self, key: RunKey, *, after: str | None, wait_seconds: float
    ) -> Sequence[RunUpdate]:
        position = int(after) if after is not None else 0
        async with self._changed:
            try:
                async with asyncio.timeout(min(wait_seconds, self._max_wait_seconds)):
                    await self._changed.wait_for(
                        lambda: self.updates_of(key)[position:]
                    )
            except TimeoutError:
                return []
            return self.updates_of(key)[position:]

    def updates_of(self, key: RunKey) -> list[RunUpdate]:
        return self._updates.get(key, [])

    async def _append(
        self,
        key: RunKey,
        *,
        payload: str | None = None,
        closed: bool = False,
        failure: RunFailure | None = None,
    ) -> None:
        async with self._changed:
            updates = self._updates.setdefault(key, [])
            updates.append(
                RunUpdate(
                    cursor=str(len(updates) + 1),
                    payload=payload,
                    closed=closed,
                    failure=failure,
                )
            )
            self._changed.notify_all()


class CountingRunSignal(RunSignal):
    def __init__(self) -> None:
        self.notified = 0

    async def notify(self) -> None:
        self.notified += 1

    async def notifications(self) -> AsyncGenerator[None]:
        await asyncio.Event().wait()
        yield
