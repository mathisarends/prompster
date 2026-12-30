from fastapi import status
from fastapi_canon import Error
from fastapi_canon.error import Conflict

from backend.features.oauth_connections.application import (
    SpotifyConnectionNotFoundError,
    SpotifyTokenRevokedError,
)

SPOTIFY_CONNECTION_NOT_FOUND_ERROR = Conflict(
    SpotifyConnectionNotFoundError, title="Spotify is not connected"
)
SPOTIFY_TOKEN_REVOKED_ERROR = Error(
    error=SpotifyTokenRevokedError,
    status=status.HTTP_410_GONE,
    code="spotify_token_revoked",
    title="Spotify access revoked",
)
