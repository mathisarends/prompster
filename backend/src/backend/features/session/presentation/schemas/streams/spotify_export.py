from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field

from backend.features.session.presentation.schemas.playlist import (
    SpotifyPlaylistExportResponse,
)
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
