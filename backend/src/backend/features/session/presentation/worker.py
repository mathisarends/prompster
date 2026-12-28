from fastapi_canon import Background, Inject, Scoped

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

_LOOK_FOR_ABANDONED_RUNS_EVERY_SECONDS = 30.0

run_jobs = Background()


async def _claim(
    queue: Inject[Scoped[RunQueue]], options: Inject[RunWorkerOptions]
) -> Run | None:
    async with queue.open() as runs:
        return await runs.claim(lease_seconds=options.lease_seconds)


def _concurrency(options: Inject[RunWorkerOptions]) -> int:
    return options.concurrency


@run_jobs.consume(_claim, concurrency=_concurrency, wakeup=RunQueued)
async def execute_run(run: Run, execute: Inject[ExecuteRun]) -> None:
    await execute(run, encode=encode_session_event)


@run_jobs.listener()
async def wake_for_queued_runs(
    signal: Inject[RunSignal], queued: Inject[RunQueued]
) -> None:
    async for _ in signal.notifications():
        queued.set()


@run_jobs.every(seconds=_LOOK_FOR_ABANDONED_RUNS_EVERY_SECONDS)
async def close_abandoned_runs(abandoned: Inject[AbandonedRuns]) -> None:
    await abandoned.close()
