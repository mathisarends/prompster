from fastapi import Query, Response, status
from fastapi_canon import CanonResponse, Inject, Router

from backend.features.session.application import (
    AddSpotifyTrack,
    ExportPlaylistPdf,
    Sessions,
)
from backend.features.session.presentation.errors import (
    INVALID_SPOTIFY_TRACK_URI_ERROR,
    PLAYLIST_TRACK_LIMIT_EXCEEDED_ERROR,
    PLAYLIST_TRACK_NOT_FOUND_ERROR,
    SESSION_PLAYLIST_EMPTY_ERROR,
    SPOTIFY_TRACK_NOT_FOUND_ERROR,
    SPOTIFY_TRACK_YEAR_MISSING_ERROR,
)
from backend.features.session.presentation.identifiers import SessionId
from backend.features.session.presentation.mappers.playlist import (
    to_playlist_track_response,
)
from backend.features.session.presentation.schemas.playlist import (
    AddPlaylistTrackRequest,
    AddSpotifyPlaylistTrackRequest,
    PlaylistTrackId,
    PlaylistTrackResponse,
)
from backend.shared.authentication import AuthenticatedUser

router = Router(namespace="session")


@router.post(
    "/tracks",
    status_code=status.HTTP_201_CREATED,
    raises=[PLAYLIST_TRACK_LIMIT_EXCEEDED_ERROR],
)
async def add_track(
    session_id: SessionId,
    current_user: Inject[AuthenticatedUser],
    body: AddPlaylistTrackRequest,
    *,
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


@router.post(
    "/tracks/spotify",
    status_code=status.HTTP_201_CREATED,
    raises=[
        PLAYLIST_TRACK_LIMIT_EXCEEDED_ERROR,
        INVALID_SPOTIFY_TRACK_URI_ERROR,
        SPOTIFY_TRACK_NOT_FOUND_ERROR,
        SPOTIFY_TRACK_YEAR_MISSING_ERROR,
    ],
)
async def add_spotify_track(
    session_id: SessionId,
    current_user: Inject[AuthenticatedUser],
    body: AddSpotifyPlaylistTrackRequest,
    *,
    add_spotify_track: Inject[AddSpotifyTrack],
) -> PlaylistTrackResponse:
    track = await add_spotify_track(
        session_id=session_id, user_id=current_user.id, spotify_uri=body.spotify_uri
    )
    return to_playlist_track_response(track)


@router.delete(
    "/tracks/{track_id}",
    raises=[PLAYLIST_TRACK_NOT_FOUND_ERROR],
    response=CanonResponse.empty(),
)
async def remove_track(
    session_id: SessionId,
    track_id: PlaylistTrackId,
    current_user: Inject[AuthenticatedUser],
    *,
    service: Inject[Sessions],
) -> None:
    await service.remove_track(
        session_id=session_id,
        user_id=current_user.id,
        track_id=track_id,
    )


@router.get(
    "/playlist/pdf",
    raises=[SESSION_PLAYLIST_EMPTY_ERROR],
    response=CanonResponse.binary(
        "application/pdf",
        description="Playlist deck PDF.",
        headers=("Content-Disposition",),
    ),
)
async def export_pdf(
    session_id: SessionId,
    current_user: Inject[AuthenticatedUser],
    export_playlist_pdf: Inject[ExportPlaylistPdf],
    *,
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
