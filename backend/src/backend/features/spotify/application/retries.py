from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SpotifyRetry:
    attempt: int
    max_attempts: int
    retry_in_seconds: float


type RetrySink = Callable[[SpotifyRetry], None]

_retry_sink: ContextVar[RetrySink | None] = ContextVar(
    "spotify_retry_sink", default=None
)


def report_retry(retry: SpotifyRetry) -> None:
    sink = _retry_sink.get()
    if sink is not None:
        sink(retry)


@contextmanager
def forward_retries_to(sink: RetrySink) -> Iterator[None]:
    token = _retry_sink.set(sink)
    try:
        yield
    finally:
        _retry_sink.reset(token)
