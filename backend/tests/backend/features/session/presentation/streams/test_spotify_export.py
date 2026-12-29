import asyncio
from unittest.mock import AsyncMock, Mock
from uuid import UUID

import pytest

from backend.features.session.application import (
    ExportedSpotifyPlaylist,
    SpotifyExport,
)
from backend.features.session.domain import EmptyPlaylistError
from backend.features.session.presentation.streams.spotify_export import (
    spotify_export_events,
)
from backend.features.spotify.application import SpotifyRetry, report_retry

_RETRY = SpotifyRetry(attempt=1, max_attempts=3, retry_in_seconds=0.5)


@pytest.mark.parametrize(
    "stage,write_count", [("validate_and_plan", 0), ("write_to_spotify", 1)]
)
def test_export_failures_propagate_to_the_stream(stage, write_count):
    exporter = Mock(spec=SpotifyExport)
    getattr(exporter, stage).side_effect = EmptyPlaylistError("empty")

    async def collect():
        return [
            event
            async for event in await spotify_export_events(
                exporter, session_id=UUID(int=1), user_id=UUID(int=2)
            )
        ]

    with pytest.raises(EmptyPlaylistError):
        asyncio.run(collect())
    assert exporter.write_to_spotify.await_count == write_count


def test_export_stream_delivers_retries_and_final_playlist():
    session_id, user_id = UUID(int=3), UUID(int=4)
    exporter = Mock(spec=SpotifyExport)
    plan = object()
    exporter.validate_and_plan.return_value = plan

    async def execute(_):
        report_retry(_RETRY)
        report_retry(_RETRY)
        return ExportedSpotifyPlaylist(
            id="playlist",
            name="Test",
            description="",
            url="https://example.com",
            track_count=2,
        )

    exporter.write_to_spotify = AsyncMock(side_effect=execute)

    async def collect():
        return [
            event
            async for event in await spotify_export_events(
                exporter, session_id=session_id, user_id=user_id
            )
        ]

    events = asyncio.run(collect())
    assert [event.type for event in events] == [
        "spotify_export.retry",
        "spotify_export.retry",
        "spotify_export.completed",
    ]
    assert events[0].attempt == 1
    assert events[0].max_attempts == 3
    assert events[0].retry_in_seconds == 0.5
    assert events[2].playlist.id == "playlist"
    assert events[2].playlist.track_count == 2
    exporter.validate_and_plan.assert_awaited_once_with(
        session_id=session_id, user_id=user_id
    )
    exporter.write_to_spotify.assert_awaited_once_with(plan)


def test_closing_export_stream_cancels_and_awaits_execution():
    exporter = Mock(spec=SpotifyExport)
    closed = False

    async def execute(_):
        nonlocal closed
        try:
            report_retry(_RETRY)
            await asyncio.Event().wait()
        finally:
            closed = True

    exporter.write_to_spotify = AsyncMock(side_effect=execute)

    async def run():
        stream = await spotify_export_events(
            exporter, session_id=UUID(int=5), user_id=UUID(int=6)
        )
        event = await anext(stream)
        await stream.aclose()
        return event

    event = asyncio.run(run())

    assert event.type == "spotify_export.retry"
    assert closed
