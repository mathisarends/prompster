import asyncio
from collections.abc import AsyncGenerator
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field

from backend.features.session.application import SpotifyExport, SpotifyExportPlan
from backend.features.session.presentation.playlist import (
    SpotifyPlaylistExportResponse,
    to_spotify_playlist_export_response,
)
from backend.features.spotify.application import SpotifyRetry, forward_retries_to
from backend.presentation import Schema


class SpotifyExportEventType(StrEnum):
    RETRY = "spotify_export.retry"
    COMPLETED = "spotify_export.completed"


class _SpotifyExportEventSchema(Schema):
    type: SpotifyExportEventType


class SpotifyExportRetryEvent(_SpotifyExportEventSchema):
    type: Literal[SpotifyExportEventType.RETRY] = SpotifyExportEventType.RETRY
    attempt: int
    max_attempts: int
    retry_in_seconds: float | None = None


class SpotifyExportCompletedEvent(_SpotifyExportEventSchema):
    type: Literal[SpotifyExportEventType.COMPLETED] = SpotifyExportEventType.COMPLETED
    playlist: SpotifyPlaylistExportResponse


type SpotifyExportEvent = Annotated[
    SpotifyExportRetryEvent | SpotifyExportCompletedEvent,
    Field(discriminator="type"),
]


async def spotify_export_events(
    exporter: SpotifyExport,
    *,
    session_id: UUID,
    user_id: UUID,
) -> AsyncGenerator[SpotifyExportEvent]:
    plan = await exporter.validate_and_plan(session_id=session_id, user_id=user_id)
    return _write_playlist(exporter, plan)


async def _write_playlist(
    exporter: SpotifyExport, plan: SpotifyExportPlan
) -> AsyncGenerator[SpotifyExportEvent]:
    execution: asyncio.Task | None = None
    getter: asyncio.Task | None = None
    try:
        retries: asyncio.Queue[SpotifyRetry] = asyncio.Queue()
        with forward_retries_to(retries):
            execution = asyncio.create_task(exporter.write_to_spotify(plan))
            while not execution.done():
                getter = asyncio.create_task(retries.get())
                done, _ = await asyncio.wait(
                    {execution, getter}, return_when=asyncio.FIRST_COMPLETED
                )
                if getter in done:
                    yield _to_retry_event(getter.result())
                else:
                    getter.cancel()
                    await asyncio.gather(getter, return_exceptions=True)
            exported = execution.result()
            while not retries.empty():
                yield _to_retry_event(retries.get_nowait())
        yield SpotifyExportCompletedEvent(
            playlist=to_spotify_playlist_export_response(exported)
        )
    finally:
        if getter is not None and not getter.done():
            getter.cancel()
            await asyncio.gather(getter, return_exceptions=True)
        if execution is not None and not execution.done():
            execution.cancel()
            await asyncio.gather(execution, return_exceptions=True)


def _to_retry_event(retry: SpotifyRetry) -> SpotifyExportRetryEvent:
    return SpotifyExportRetryEvent(
        attempt=retry.attempt,
        max_attempts=retry.max_attempts,
        retry_in_seconds=retry.retry_in_seconds,
    )
