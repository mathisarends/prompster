import asyncio
import logging
from collections.abc import Callable
from contextlib import aclosing
from dataclasses import dataclass
from datetime import timedelta

from canon import Scoped

from backend.features.session.application.events import Event
from backend.features.session.application.runs import (
    Run,
    RunFailure,
    RunFeed,
    RunInterruptedError,
    RunQueue,
)
from backend.features.session.application.turn import Turn

logger = logging.getLogger(__name__)

_RENEWALS_PER_LEASE = 3
_WORKER_STOPPED = "The worker stopped before the turn ended."


class RunQueued(asyncio.Event):
    pass


@dataclass(frozen=True, slots=True)
class RunWorkerOptions:
    concurrency: int = 8
    grace: timedelta = timedelta(seconds=30)
    lease_seconds: float = 60.0


class ExecuteRun:
    def __init__(
        self,
        turn: Scoped[Turn],
        feed: RunFeed,
        runs: Scoped[RunQueue],
        options: RunWorkerOptions,
    ) -> None:
        self._turn = turn
        self._feed = feed
        self._runs = runs
        self._lease_seconds = options.lease_seconds

    async def __call__(self, run: Run, *, encode: Callable[[Event], str]) -> None:
        failure: RunFailure | None = None
        lease = asyncio.create_task(self._keep_lease(run))
        try:
            async with (
                self._turn.open() as turn,
                aclosing(turn.events(run)) as events,
            ):
                async for event in events:
                    await self._feed.publish(run.key, encode(event))
        except asyncio.CancelledError:
            failure = RunFailure.of(RunInterruptedError(_WORKER_STOPPED))
            raise
        except Exception as error:
            logger.exception("Run %s of session %s failed", run.id, run.session_id)
            failure = RunFailure.of(error)
        finally:
            lease.cancel()
            await asyncio.shield(self._finish(run, failure))

    async def _keep_lease(self, run: Run) -> None:
        while True:
            await asyncio.sleep(self._lease_seconds / _RENEWALS_PER_LEASE)
            try:
                async with self._runs.open() as runs:
                    await runs.renew(run.id, lease_seconds=self._lease_seconds)
            except Exception:
                logger.exception("Could not renew the lease of run %s", run.id)

    async def _finish(self, run: Run, failure: RunFailure | None) -> None:
        async with self._runs.open() as runs:
            await runs.remove(run.id)
        await self._feed.close(run.key, failure=failure)


class AbandonedRuns:
    def __init__(self, runs: RunQueue, feed: RunFeed) -> None:
        self._runs = runs
        self._feed = feed

    async def close(self) -> int:
        abandoned = await self._runs.remove_expired()
        failure = RunFailure.of(RunInterruptedError(_WORKER_STOPPED))
        for run in abandoned:
            logger.warning("Run %s of session %s was abandoned", run.id, run.session_id)
            await self._feed.close(run.key, failure=failure)
        return len(abandoned)
