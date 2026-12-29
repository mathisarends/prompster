from dataclasses import dataclass
from uuid import UUID

from canon import Scoped

from backend.features.oauth_connections.application import (
    GetSpotifyAccessToken,
    SpotifyConnectionNotFoundError,
    SpotifyTokenRevokedError,
)
from backend.features.session.application.access import get_authorized_session
from backend.features.session.application.ports import (
    PlaylistMetadataGenerator,
    PlaylistMetadataTrack,
)
from backend.features.session.domain import (
    EmptyPlaylistError,
    NoSpotifyTracksError,
    PlaylistTrack,
    SessionRepository,
    SpotifyConnectionRequiredError,
)
from backend.features.spotify.application import SpotifyPlaylistCreator
from backend.features.user.domain import UserRepository

_NAME_PREFIX = "prompster · "
_NAME_MAX_LENGTH = 100
_DESCRIPTION_MAX_LENGTH = 300
_PLAYLIST_URL_TEMPLATE = "https://open.spotify.com/playlist/{playlist_id}"


@dataclass(frozen=True, slots=True)
class ExportedSpotifyPlaylist:
    id: str
    name: str
    description: str
    url: str
    track_count: int


@dataclass(frozen=True, slots=True)
class SpotifyExportPlan:
    session_id: UUID
    access_token: str
    name: str
    description: str
    track_uris: tuple[str, ...]
    existing_playlist_id: str | None


class SpotifyExport:
    def __init__(
        self,
        sessions: Scoped[SessionRepository],
        users: Scoped[UserRepository],
        metadata_generator: Scoped[PlaylistMetadataGenerator],
        spotify_playlist_creator: SpotifyPlaylistCreator,
        get_spotify_access_token: Scoped[GetSpotifyAccessToken],
    ) -> None:
        self._sessions = sessions
        self._users = users
        self._metadata_generator = metadata_generator
        self._spotify_playlist_creator = spotify_playlist_creator
        self._get_spotify_access_token = get_spotify_access_token

    async def export(
        self, *, session_id: UUID, user_id: UUID
    ) -> ExportedSpotifyPlaylist:
        plan = await self.validate_and_plan(session_id=session_id, user_id=user_id)
        return await self.write_to_spotify(plan)

    async def validate_and_plan(
        self, *, session_id: UUID, user_id: UUID
    ) -> SpotifyExportPlan:
        await self._require_spotify_connection(user_id=user_id)
        async with self._sessions.open() as sessions:
            session = await get_authorized_session(
                sessions, session_id=session_id, user_id=user_id
            )
        playlist = session.playlist
        if playlist is None or not playlist.tracks:
            raise EmptyPlaylistError(
                f"Session {session.id} has no playlist tracks to export."
            )

        track_uris = tuple(
            track.spotify_uri for track in playlist.tracks if track.spotify_uri
        )
        if not track_uris:
            raise NoSpotifyTracksError(
                f"Session {session.id} playlist has no tracks linked to Spotify."
            )

        access_token = await self._require_spotify_access_token(user_id=user_id)

        metadata_tracks = [self._to_metadata_track(track) for track in playlist.tracks]
        async with self._metadata_generator.open() as generator:
            metadata = await generator.generate(metadata_tracks)

        return SpotifyExportPlan(
            session_id=session.id,
            access_token=access_token,
            name=self._build_name(metadata.name),
            description=metadata.description[:_DESCRIPTION_MAX_LENGTH],
            track_uris=track_uris,
            existing_playlist_id=playlist.spotify_playlist_id or None,
        )

    async def write_to_spotify(
        self, plan: SpotifyExportPlan
    ) -> ExportedSpotifyPlaylist:
        if plan.existing_playlist_id:
            playlist_id = await self._update_existing_playlist(
                playlist_id=plan.existing_playlist_id,
                access_token=plan.access_token,
                name=plan.name,
                description=plan.description,
                track_uris=list(plan.track_uris),
            )
        else:
            playlist_id = await self._create_new_playlist(
                access_token=plan.access_token,
                name=plan.name,
                description=plan.description,
                track_uris=list(plan.track_uris),
            )
            await self._remember_spotify_playlist(
                session_id=plan.session_id, playlist_id=playlist_id
            )

        return ExportedSpotifyPlaylist(
            id=playlist_id,
            name=plan.name,
            description=plan.description,
            url=_PLAYLIST_URL_TEMPLATE.format(playlist_id=playlist_id),
            track_count=len(plan.track_uris),
        )

    async def _remember_spotify_playlist(
        self, *, session_id: UUID, playlist_id: str
    ) -> None:
        async with self._sessions.open() as sessions:
            session = await sessions.get_by_id(session_id=session_id)
            if session.playlist is not None:
                session.playlist.spotify_playlist_id = playlist_id
                await sessions.save(session=session)

    async def _require_spotify_connection(self, *, user_id: UUID) -> None:
        async with self._users.open() as users:
            user = await users.get_by_id(user_id=user_id)
        if user is None or not user.spotify.connected:
            raise SpotifyConnectionRequiredError(
                f"User {user_id} has no connected Spotify account."
            )

    async def _require_spotify_access_token(self, *, user_id: UUID) -> str:
        try:
            async with self._get_spotify_access_token.open() as get_access_token:
                token = await get_access_token(user_id=user_id)
        except (
            SpotifyConnectionNotFoundError,
            SpotifyTokenRevokedError,
        ) as exc:
            raise SpotifyConnectionRequiredError(
                f"User {user_id} has no connected Spotify account."
            ) from exc
        return token.access_token

    async def _create_new_playlist(
        self,
        *,
        access_token: str,
        name: str,
        description: str,
        track_uris: tuple[str, ...],
    ) -> str:
        playlist_id = await self._spotify_playlist_creator.create_private_playlist(
            access_token=access_token,
            name=name,
            description=description,
        )
        await self._spotify_playlist_creator.replace_playlist_tracks(
            access_token=access_token,
            playlist_id=playlist_id,
            track_uris=track_uris,
        )
        return playlist_id

    async def _update_existing_playlist(
        self,
        *,
        playlist_id: str,
        access_token: str,
        name: str,
        description: str,
        track_uris: tuple[str, ...],
    ) -> str:
        await self._spotify_playlist_creator.update_playlist_details(
            access_token=access_token,
            playlist_id=playlist_id,
            name=name,
            description=description,
        )
        await self._spotify_playlist_creator.replace_playlist_tracks(
            access_token=access_token,
            playlist_id=playlist_id,
            track_uris=track_uris,
        )
        return playlist_id

    def _build_name(self, generated_name: str) -> str:
        max_suffix = _NAME_MAX_LENGTH - len(_NAME_PREFIX)
        return f"{_NAME_PREFIX}{generated_name.strip()[:max_suffix]}"

    def _to_metadata_track(self, track: PlaylistTrack) -> PlaylistMetadataTrack:
        return PlaylistMetadataTrack(
            title=track.title,
            artist=track.artist,
            year=track.year,
        )
