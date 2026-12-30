from canon.errors import Conflict, Error
from fastapi import status

from backend.features.oauth_connections.application import (
    SpotifyConnectionNotFoundError,
    SpotifyTokenRevokedError,
)

SPOTIFY_CONNECTION_NOT_FOUND_ERROR = Conflict(
    SpotifyConnectionNotFoundError, title="Spotify is not connected"
)
SPOTIFY_TOKEN_REVOKED_ERROR = Error(
    SpotifyTokenRevokedError,
    status=status.HTTP_410_GONE,
    title="Spotify access revoked",
)
