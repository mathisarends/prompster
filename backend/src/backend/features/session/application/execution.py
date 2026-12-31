import asyncio
from collections.abc import Callable
from contextlib import aclosing
from dataclasses import dataclass

import structlog

from backend.features.session.application.errors import RunInterruptedError
from backend.features.session.application.events import Event
from backend.features.session.application.runs import Run, RunFailure, RunFeed, RunQueue
from backend.features.session.application.turn import Turn
from backend.shared.scopes import UnitOfWork

logger = structlog.get_logger(__name__)

_WORKER_STOPPED = "The worker stopped before the turn ended."


class RunQueued(asyncio.Event):
    pass


@dataclass(frozen=True, slots=True)
class RunWorkerOptions:
    concurrency: int = 8
    grace_seconds: float = 30.0
    lease_seconds: float = 60.0


class ExecuteRun:
    def __init__(
        self,
        turn: UnitOfWork[Turn],
        feed: RunFeed,
        runs: UnitOfWork[RunQueue],
    ) -> None:
        self._turn = turn
        self._feed = feed
        self._runs = runs

    async def __call__(self, run: Run, *, encode: Callable[[Event], str]) -> None:
        failure: RunFailure | None = None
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
            failure = RunFailure.of(error)
            error.add_note(f"Run {run.id} of session {run.session_id} failed")
            raise
        finally:
            await asyncio.shield(self._finish(run, failure))

    async def _finish(self, run: Run, failure: RunFailure | None) -> None:
        async with self._runs.open() as runs:
            if not await runs.remove(run.id):
                return
        await self._feed.close(run.key, failure=failure)


class AbandonedRuns:
    def __init__(self, runs: RunQueue, feed: RunFeed) -> None:
        self._runs = runs
        self._feed = feed

    async def close(self) -> int:
        abandoned = await self._runs.remove_expired()
        failure = RunFailure.of(RunInterruptedError(_WORKER_STOPPED))
        for run in abandoned:
            logger.warning("run.abandoned", run_id=run.id, session_id=run.session_id)
            await self._feed.close(run.key, failure=failure)
        return len(abandoned)
