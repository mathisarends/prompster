"""Bridge the Spotify client's synchronous retry hook to streamed progress.

The client fires its retry callbacks synchronously from deep inside an awaited
HTTP call. The caller installs a sink (via :func:`retry_sink`) for the duration
of the work; the playlist-creator adapter translates every retry to a
:class:`SpotifyRetry` and forwards it with :func:`report_retry`.

The sink lives in a :class:`~contextvars.ContextVar` so it propagates down the
``await`` chain (and into a worker ``Task`` whose context is copied at creation)
without threading a callback through the application layer.
"""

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
    """Forward a retry to the active sink, if one is installed."""
    sink = _retry_sink.get()
    if sink is not None:
        sink(retry)


@contextmanager
def retry_sink(sink: RetrySink) -> Iterator[None]:
    """Install ``sink`` as the active retry sink for the duration of the block."""
    token = _retry_sink.set(sink)
    try:
        yield
    finally:
        _retry_sink.reset(token)
