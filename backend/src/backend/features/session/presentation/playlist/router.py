from typing import Annotated

from canon import Feature, contract, inject
from canon.integrations import http
from fastapi import Query, Response, status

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
from backend.features.session.presentation.identifiers import SessionId
from backend.features.session.presentation.playlist.mapper import (
    to_playlist_track_response,
)
from backend.features.session.presentation.playlist.schema import (
    AddPlaylistTrackRequest,
    AddSpotifyPlaylistTrackRequest,
    PlaylistTrackId,
    PlaylistTrackResponse,
)
from backend.presentation.authentication import Authentication
from backend.shared.authentication import AuthenticatedUser


class Playlist(
    Feature,
    name="session",
    requires=Authentication.signed_in,
    raises=[SESSION_NOT_FOUND_ERROR, SESSION_ACCESS_DENIED_ERROR],
):
    current_user = inject(AuthenticatedUser)

    @http.post(
        "/api/v1/sessions/{session_id}/tracks", status_code=status.HTTP_201_CREATED
    )
    @contract(raises=[PLAYLIST_TRACK_LIMIT_EXCEEDED_ERROR])
    async def add_track(
        self,
        session_id: SessionId,
        body: AddPlaylistTrackRequest,
        *,
        service: Sessions = inject(),
    ) -> PlaylistTrackResponse:
        track = await service.add_track(
            session_id=session_id,
            user_id=self.current_user.id,
            title=body.title,
            artist=body.artist,
            year=body.year,
            spotify_uri=body.spotify_uri,
            cover_url=body.cover_url,
        )
        return to_playlist_track_response(track)

    @http.post(
        "/api/v1/sessions/{session_id}/tracks/spotify",
        status_code=status.HTTP_201_CREATED,
    )
    @contract(
        raises=[
            PLAYLIST_TRACK_LIMIT_EXCEEDED_ERROR,
            INVALID_SPOTIFY_TRACK_URI_ERROR,
            SPOTIFY_TRACK_NOT_FOUND_ERROR,
            SPOTIFY_TRACK_YEAR_MISSING_ERROR,
        ]
    )
    async def add_spotify_track(
        self,
        session_id: SessionId,
        body: AddSpotifyPlaylistTrackRequest,
        *,
        add_spotify_track: AddSpotifyTrack = inject(),
    ) -> PlaylistTrackResponse:
        track = await add_spotify_track(
            session_id=session_id,
            user_id=self.current_user.id,
            spotify_uri=body.spotify_uri,
        )
        return to_playlist_track_response(track)

    @http.delete(
        "/api/v1/sessions/{session_id}/tracks/{track_id}",
        status_code=status.HTTP_204_NO_CONTENT,
    )
    @contract(raises=[PLAYLIST_TRACK_NOT_FOUND_ERROR])
    async def remove_track(
        self,
        session_id: SessionId,
        track_id: PlaylistTrackId,
        *,
        service: Sessions = inject(),
    ) -> None:
        await service.remove_track(
            session_id=session_id,
            user_id=self.current_user.id,
            track_id=track_id,
        )

    @http.get("/api/v1/sessions/{session_id}/playlist/pdf")
    @contract(raises=[SESSION_PLAYLIST_EMPTY_ERROR])
    async def export_pdf(
        self,
        session_id: SessionId,
        pages: Annotated[int | None, Query(ge=1, le=100)] = None,
        *,
        export_playlist_pdf: ExportPlaylistPdf = inject(),
    ) -> Response:
        pdf = await export_playlist_pdf(
            session_id=session_id,
            user_id=self.current_user.id,
            page_limit=pages,
        )
        filename = f"session-{session_id}.pdf"
        return Response(
            content=pdf,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
