from fastapi import status
from fastapi_canon import Error

from backend.features.session.application import (
    InvalidImageAttachmentError,
    RunInProgressError,
)
from backend.features.session.domain import (
    ArtistReferenceNotFoundError,
    EmptyPlaylistError,
    InvalidPhaseTransitionError,
    NoCurrentAssistantMessageError,
    NoPendingToolCallSequenceError,
    NoSpotifyTracksError,
    PendingToolCallsError,
    PlaylistReferenceNotFoundError,
    PlaylistTrackLimitExceededError,
    PlaylistTrackNotFoundError,
    SessionAccessDeniedError,
    SessionNotFoundError,
    SpotifyConnectionRequiredError,
    ToolCallAlreadyResolvedError,
    ToolCallNotFoundError,
    UserCurationEventAlreadyConsumedError,
    UserCurationEventMissingTrackYearError,
    UserCurationEventNotFoundError,
)
from backend.features.spotify.domain import (
    InvalidTrackUriError,
    TrackNotFoundError,
    TrackYearMissingError,
)

SESSION_NOT_FOUND_ERROR = Error(
    error=SessionNotFoundError,
    status=status.HTTP_404_NOT_FOUND,
    code="session_not_found",
)
INVALID_IMAGE_ATTACHMENT_ERROR = Error(
    error=InvalidImageAttachmentError,
    status=status.HTTP_400_BAD_REQUEST,
    code="invalid_image_attachment",
)
SESSION_ACCESS_DENIED_ERROR = Error(
    error=SessionAccessDeniedError,
    status=status.HTTP_403_FORBIDDEN,
    code="session_access_denied",
)
INVALID_SESSION_PHASE_TRANSITION_ERROR = Error(
    error=InvalidPhaseTransitionError,
    status=status.HTTP_409_CONFLICT,
    code="invalid_session_phase_transition",
)
PLAYLIST_TRACK_NOT_FOUND_ERROR = Error(
    error=PlaylistTrackNotFoundError,
    status=status.HTTP_404_NOT_FOUND,
    code="playlist_track_not_found",
)
PLAYLIST_TRACK_LIMIT_EXCEEDED_ERROR = Error(
    error=PlaylistTrackLimitExceededError,
    status=status.HTTP_409_CONFLICT,
    code="playlist_track_limit_exceeded",
)
_PLAYLIST_REFERENCE_NOT_FOUND_ERROR = Error(
    error=PlaylistReferenceNotFoundError,
    status=status.HTTP_404_NOT_FOUND,
    code="playlist_reference_not_found",
)
_ARTIST_REFERENCE_NOT_FOUND_ERROR = Error(
    error=ArtistReferenceNotFoundError,
    status=status.HTTP_404_NOT_FOUND,
    code="artist_reference_not_found",
)
SESSION_PLAYLIST_EMPTY_ERROR = Error(
    error=EmptyPlaylistError,
    status=status.HTTP_400_BAD_REQUEST,
    code="session_playlist_empty",
    title="Session playlist is empty",
)
SESSION_PLAYLIST_MISSING_SPOTIFY_TRACKS_ERROR = Error(
    error=NoSpotifyTracksError,
    status=status.HTTP_400_BAD_REQUEST,
    code="session_playlist_missing_spotify_tracks",
    title="Session playlist has no Spotify tracks",
)
SESSION_EXPORT_REQUIRES_SPOTIFY_CONNECTION_ERROR = Error(
    error=SpotifyConnectionRequiredError,
    status=status.HTTP_409_CONFLICT,
    code="session_export_requires_spotify_connection",
    title="Spotify connection required",
)
_TOOL_CALL_NOT_FOUND_ERROR = Error(
    error=ToolCallNotFoundError,
    status=status.HTTP_404_NOT_FOUND,
    code="tool_call_not_found",
)
_TOOL_CALL_ALREADY_RESOLVED_ERROR = Error(
    error=ToolCallAlreadyResolvedError,
    status=status.HTTP_409_CONFLICT,
    code="tool_call_already_resolved",
)
_NO_PENDING_TOOL_CALL_SEQUENCE_ERROR = Error(
    error=NoPendingToolCallSequenceError,
    status=status.HTTP_409_CONFLICT,
    code="no_pending_tool_call_sequence",
)
PENDING_TOOL_CALLS_ERROR = Error(
    error=PendingToolCallsError,
    status=status.HTTP_409_CONFLICT,
    code="pending_tool_calls",
    title="Pending tool calls exist",
)
SESSION_RUN_IN_PROGRESS_ERROR = Error(
    error=RunInProgressError,
    status=status.HTTP_409_CONFLICT,
    code="session_run_in_progress",
    title="Session is already running",
)
_NO_CURRENT_ASSISTANT_MESSAGE_ERROR = Error(
    error=NoCurrentAssistantMessageError,
    status=status.HTTP_409_CONFLICT,
    code="no_current_assistant_message",
)
USER_CURATION_EVENT_NOT_FOUND_ERROR = Error(
    error=UserCurationEventNotFoundError,
    status=status.HTTP_404_NOT_FOUND,
    code="user_curation_event_not_found",
    title="Curation event not found",
)
USER_CURATION_EVENT_ALREADY_CONSUMED_ERROR = Error(
    error=UserCurationEventAlreadyConsumedError,
    status=status.HTTP_409_CONFLICT,
    code="user_curation_event_already_consumed",
    title="Curation event already consumed",
)
USER_CURATION_EVENT_MISSING_TRACK_YEAR_ERROR = Error(
    error=UserCurationEventMissingTrackYearError,
    status=status.HTTP_409_CONFLICT,
    code="user_curation_event_missing_track_year",
    title="Curation event track year missing",
)
INVALID_SPOTIFY_TRACK_URI_ERROR = Error(
    error=InvalidTrackUriError,
    status=status.HTTP_400_BAD_REQUEST,
    code="invalid_spotify_track_uri",
    title="Invalid Spotify track URI",
)
SPOTIFY_TRACK_NOT_FOUND_ERROR = Error(
    error=TrackNotFoundError,
    status=status.HTTP_404_NOT_FOUND,
    code="spotify_track_not_found",
)
SPOTIFY_TRACK_YEAR_MISSING_ERROR = Error(
    error=TrackYearMissingError,
    status=status.HTTP_409_CONFLICT,
    code="spotify_track_year_missing",
    title="Spotify track release year missing",
)

SESSION_ERRORS = (
    SESSION_NOT_FOUND_ERROR,
    INVALID_IMAGE_ATTACHMENT_ERROR,
    SESSION_ACCESS_DENIED_ERROR,
    INVALID_SESSION_PHASE_TRANSITION_ERROR,
    PLAYLIST_TRACK_NOT_FOUND_ERROR,
    PLAYLIST_TRACK_LIMIT_EXCEEDED_ERROR,
    _PLAYLIST_REFERENCE_NOT_FOUND_ERROR,
    _ARTIST_REFERENCE_NOT_FOUND_ERROR,
    SESSION_PLAYLIST_EMPTY_ERROR,
    SESSION_PLAYLIST_MISSING_SPOTIFY_TRACKS_ERROR,
    SESSION_EXPORT_REQUIRES_SPOTIFY_CONNECTION_ERROR,
    _TOOL_CALL_NOT_FOUND_ERROR,
    _TOOL_CALL_ALREADY_RESOLVED_ERROR,
    _NO_PENDING_TOOL_CALL_SEQUENCE_ERROR,
    PENDING_TOOL_CALLS_ERROR,
    SESSION_RUN_IN_PROGRESS_ERROR,
    _NO_CURRENT_ASSISTANT_MESSAGE_ERROR,
    USER_CURATION_EVENT_NOT_FOUND_ERROR,
    USER_CURATION_EVENT_ALREADY_CONSUMED_ERROR,
    USER_CURATION_EVENT_MISSING_TRACK_YEAR_ERROR,
    INVALID_SPOTIFY_TRACK_URI_ERROR,
    SPOTIFY_TRACK_NOT_FOUND_ERROR,
    SPOTIFY_TRACK_YEAR_MISSING_ERROR,
)
