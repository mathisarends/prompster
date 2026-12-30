import asyncio
from datetime import timedelta

from canon import Shutdown, Worker, inject
from canon.integrations.background import consume, every, listener

from backend.features.session.application import (
    AbandonedRuns,
    ExecuteRun,
    Run,
    RunQueue,
    RunQueued,
    RunSignal,
    RunWorkerOptions,
)
from backend.features.session.presentation.streams.stream import encode_session_event


class TurnWorker(Worker):
    options = inject(RunWorkerOptions)
    grace = options.grace

    async def claim(self, queue: RunQueue = inject()) -> Run | None:
        return await queue.claim(lease_seconds=self.options.lease_seconds)

    @consume(claim, concurrency=options.concurrency, wakeup=RunQueued)
    async def execute_run(self, run: Run, execute: ExecuteRun = inject()) -> None:
        await execute(run, encode=encode_session_event)

    @listener()
    async def wake_for_queued_runs(
        self,
        signal: RunSignal = inject(),
        queued: RunQueued = inject(),
        shutdown: Shutdown = inject(),
    ) -> None:
        async with asyncio.TaskGroup() as group:
            receive = group.create_task(_listen(signal, queued))
            await shutdown.wait()
            receive.cancel()

    @every(timedelta(seconds=30))
    async def close_abandoned_runs(self, abandoned: AbandonedRuns = inject()) -> None:
        await abandoned.close()


async def _listen(signal: RunSignal, queued: RunQueued) -> None:
    async for _ in signal.notifications():
        queued.set()
