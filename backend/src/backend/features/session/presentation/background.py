from fastapi_canon import Background, Inject, Lease, Scoped, ref

from backend.features.session.application import (
    AbandonedRuns,
    ExecuteRun,
    Run,
    RunQueue,
    RunQueued,
    RunSignal,
    RunWorkerOptions,
)
from backend.features.session.presentation.event_stream import encode_session_event

_LOOK_FOR_ABANDONED_RUNS_EVERY_SECONDS = 30.0

background = Background()
settings = ref(RunWorkerOptions)


async def _claim(
    queue: Inject[Scoped[RunQueue]], options: Inject[RunWorkerOptions]
) -> Run | None:
    async with queue.open() as runs:
        return await runs.claim(lease_seconds=options.lease_seconds)


async def _renew(
    run: Run, queue: Inject[Scoped[RunQueue]], options: Inject[RunWorkerOptions]
) -> bool:
    async with queue.open() as runs:
        return await runs.renew(run.id, lease_seconds=options.lease_seconds)


@background.consume(
    _claim,
    concurrency=settings.concurrency,
    wakeup=RunQueued,
    lease=Lease(_renew, ttl_seconds=settings.lease_seconds),
)
async def execute_run(run: Run, execute: Inject[ExecuteRun]) -> None:
    await execute(run, encode=encode_session_event)


@background.listener()
async def wake_for_queued_runs(
    signal: Inject[RunSignal], queued: Inject[RunQueued]
) -> None:
    async for _ in signal.notifications():
        queued.set()


@background.every(seconds=_LOOK_FOR_ABANDONED_RUNS_EVERY_SECONDS)
async def close_abandoned_runs(abandoned: Inject[AbandonedRuns]) -> None:
    await abandoned.close()
