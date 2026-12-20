from uuid import UUID

from fastapi import Query, Response, status
from fastapi_canon import APIRouter, CanonResponse, Inject

from backend.features.session.application import (
    AddSpotifyTrack,
    ExportPlaylistPdf,
    Sessions,
)
from backend.features.session.presentation.errors import (
    INVALID_SPOTIFY_TRACK_URI_ERROR,
    PLAYLIST_TRACK_LIMIT_EXCEEDED_ERROR,
    PLAYLIST_TRACK_NOT_FOUND_ERROR,
    SESSION_ACCESS_DENIED_ERROR,
    SESSION_NOT_FOUND_ERROR,
    SESSION_PLAYLIST_EMPTY_ERROR,
    SPOTIFY_TRACK_NOT_FOUND_ERROR,
    SPOTIFY_TRACK_YEAR_MISSING_ERROR,
)
from backend.features.session.presentation.playlist.mapper import (
    to_playlist_track_response,
)
from backend.features.session.presentation.playlist.schema import (
    AddPlaylistTrackRequest,
    AddSpotifyPlaylistTrackRequest,
    PlaylistTrackResponse,
)
from backend.shared.authentication import AuthenticatedUser

playlist_router = APIRouter(
    prefix="/sessions",
    tags=["sessions"],
)


@playlist_router.post(
    "/{session_id}/tracks",
    response_model=PlaylistTrackResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="add_playlist_track",
    raises=(
        SESSION_NOT_FOUND_ERROR,
        SESSION_ACCESS_DENIED_ERROR,
        PLAYLIST_TRACK_LIMIT_EXCEEDED_ERROR,
    ),
)
async def add_session_playlist_track(
    session_id: UUID,
    current_user: Inject[AuthenticatedUser],
    body: AddPlaylistTrackRequest,
    service: Inject[Sessions],
) -> PlaylistTrackResponse:
    track = await service.add_track(
        session_id=session_id,
        user_id=current_user.id,
        title=body.title,
        artist=body.artist,
        year=body.year,
        spotify_uri=body.spotify_uri,
        cover_url=body.cover_url,
    )
    return to_playlist_track_response(track)


@playlist_router.post(
    "/{session_id}/tracks/spotify",
    response_model=PlaylistTrackResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="add_spotify_playlist_track",
    raises=(
        SESSION_NOT_FOUND_ERROR,
        SESSION_ACCESS_DENIED_ERROR,
        PLAYLIST_TRACK_LIMIT_EXCEEDED_ERROR,
        INVALID_SPOTIFY_TRACK_URI_ERROR,
        SPOTIFY_TRACK_NOT_FOUND_ERROR,
        SPOTIFY_TRACK_YEAR_MISSING_ERROR,
    ),
)
async def add_session_spotify_playlist_track(
    session_id: UUID,
    current_user: Inject[AuthenticatedUser],
    body: AddSpotifyPlaylistTrackRequest,
    add_spotify_track: Inject[AddSpotifyTrack],
) -> PlaylistTrackResponse:
    track = await add_spotify_track(
        session_id=session_id, user_id=current_user.id, spotify_uri=body.spotify_uri
    )
    return to_playlist_track_response(track)


@playlist_router.delete(
    "/{session_id}/tracks/{track_id}",
    operation_id="remove_playlist_track",
    raises=(
        SESSION_NOT_FOUND_ERROR,
        SESSION_ACCESS_DENIED_ERROR,
        PLAYLIST_TRACK_NOT_FOUND_ERROR,
    ),
    response=CanonResponse.empty(),
)
async def remove_session_playlist_track(
    session_id: UUID,
    track_id: UUID,
    current_user: Inject[AuthenticatedUser],
    service: Inject[Sessions],
) -> Response:
    await service.remove_track(
        session_id=session_id,
        user_id=current_user.id,
        track_id=track_id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@playlist_router.get(
    "/{session_id}/playlist/pdf",
    operation_id="export_session_playlist",
    raises=(
        SESSION_NOT_FOUND_ERROR,
        SESSION_ACCESS_DENIED_ERROR,
        SESSION_PLAYLIST_EMPTY_ERROR,
    ),
    response=CanonResponse.binary(
        "application/pdf",
        description="Playlist deck PDF.",
        headers=("Content-Disposition",),
    ),
)
async def export_session_playlist(
    session_id: UUID,
    current_user: Inject[AuthenticatedUser],
    export_playlist_pdf: Inject[ExportPlaylistPdf],
    pages: int | None = Query(default=None, ge=1, le=100),
) -> Response:
    pdf = await export_playlist_pdf(
        session_id=session_id,
        user_id=current_user.id,
        page_limit=pages,
    )
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="session-{session_id}.pdf"'
        },
    )
