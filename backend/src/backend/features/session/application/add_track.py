from uuid import UUID

from backend.features.session.application.service import Sessions
from backend.features.session.domain import PlaylistTrack
from backend.features.spotify.application import SpotifySearch


class AddSpotifyTrack:
    def __init__(self, sessions: Sessions, spotify_search: SpotifySearch) -> None:
        self._sessions = sessions
        self._spotify_search = spotify_search

    async def __call__(
        self, *, session_id: UUID, user_id: UUID, spotify_uri: str
    ) -> PlaylistTrack:
        track = await self._spotify_search.get_track(spotify_uri=spotify_uri)
        assert track.year is not None
        return await self._sessions.add_track(
            session_id=session_id,
            user_id=user_id,
            title=track.title,
            artist=track.artist,
            year=track.year,
            spotify_uri=f"spotify:track:{track.id}",
            cover_url=track.cover_url,
        )
