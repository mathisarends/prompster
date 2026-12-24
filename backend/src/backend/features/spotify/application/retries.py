from asyncio import Queue
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SpotifyRetry:
    attempt: int
    max_attempts: int
    retry_in_seconds: float


_retry_queue: ContextVar[Queue[SpotifyRetry] | None] = ContextVar(
    "spotify_retry_queue", default=None
)


def report_retry(retry: SpotifyRetry) -> None:
    queue = _retry_queue.get()
    if queue is not None:
        queue.put_nowait(retry)


@contextmanager
def forward_retries_to(queue: Queue[SpotifyRetry]) -> Iterator[None]:
    token = _retry_queue.set(queue)
    try:
        yield
    finally:
        _retry_queue.reset(token)
