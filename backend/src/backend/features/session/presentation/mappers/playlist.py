from backend.features.session.application import (
    ExportedSpotifyPlaylist,
)
from backend.features.session.domain import (
    Playlist,
    PlaylistTrack,
    UserCurationEvent,
)
from backend.features.session.presentation.schemas.playlist import (
    PlaylistResponse,
    PlaylistTrackResponse,
    SpotifyPlaylistExportResponse,
    UserCurationEventResponse,
)


def to_playlist_track_response(track: PlaylistTrack) -> PlaylistTrackResponse:
    return PlaylistTrackResponse(
        id=track.id,
        title=track.title,
        artist=track.artist,
        year=track.year,
        spotify_uri=track.spotify_uri,
        cover_url=track.cover_url,
    )


def to_spotify_playlist_export_response(
    exported: ExportedSpotifyPlaylist,
) -> SpotifyPlaylistExportResponse:
    return SpotifyPlaylistExportResponse(
        id=exported.id,
        name=exported.name,
        description=exported.description,
        url=exported.url,
        track_count=exported.track_count,
    )


def to_playlist_response(playlist: Playlist | None) -> PlaylistResponse | None:
    if playlist is None:
        return None
    tracks = [to_playlist_track_response(track) for track in playlist.tracks]
    return PlaylistResponse(
        id=playlist.id,
        name=playlist.name,
        tracks=tracks,
    )


def to_user_curation_event_response(
    event: UserCurationEvent,
) -> UserCurationEventResponse:
    return UserCurationEventResponse(
        id=event.id,
        event_type=event.event_type.value,
        track_id=event.track_id,
        track_title=event.track_title,
        track_artist=event.track_artist,
        track_year=event.track_year,
        track_spotify_uri=event.track_spotify_uri,
        track_cover_url=event.track_cover_url,
        occurred_at=event.occurred_at,
    )
