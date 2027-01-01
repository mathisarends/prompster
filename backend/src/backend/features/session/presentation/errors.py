from fastapi import status
from fastapi_canon import Error
from fastapi_canon.error import Conflict, Forbidden, NotFound, Unavailable

from backend.features.session.application import (
    InvalidImageAttachmentError,
    RunFailedError,
    RunInProgressError,
    RunInterruptedError,
)
from backend.features.session.domain import (
    EmptyPlaylistError,
    InvalidPhaseTransitionError,
    NoCurrentAssistantMessageError,
    NoPendingToolCallSequenceError,
    NoSpotifyTracksError,
    PendingToolCallsError,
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

SESSION_NOT_FOUND = NotFound(SessionNotFoundError)
INVALID_IMAGE_ATTACHMENT = Error(
    error=InvalidImageAttachmentError,
    status=status.HTTP_400_BAD_REQUEST,
    code="invalid_image_attachment",
)
SESSION_ACCESS_DENIED = Forbidden(SessionAccessDeniedError)
INVALID_SESSION_PHASE_TRANSITION = Conflict(
    InvalidPhaseTransitionError, code="invalid_session_phase_transition"
)
PLAYLIST_TRACK_NOT_FOUND = NotFound(PlaylistTrackNotFoundError)
PLAYLIST_TRACK_LIMIT_EXCEEDED = Conflict(PlaylistTrackLimitExceededError)
SESSION_PLAYLIST_EMPTY = Error(
    error=EmptyPlaylistError,
    status=status.HTTP_400_BAD_REQUEST,
    code="session_playlist_empty",
    title="Session playlist is empty",
)
SESSION_PLAYLIST_MISSING_SPOTIFY_TRACKS = Error(
    error=NoSpotifyTracksError,
    status=status.HTTP_400_BAD_REQUEST,
    code="session_playlist_missing_spotify_tracks",
    title="Session playlist has no Spotify tracks",
)
SESSION_EXPORT_REQUIRES_SPOTIFY_CONNECTION = Conflict(
    SpotifyConnectionRequiredError,
    code="session_export_requires_spotify_connection",
    title="Spotify connection required",
)
TOOL_CALL_NOT_FOUND = NotFound(ToolCallNotFoundError)
TOOL_CALL_ALREADY_RESOLVED = Conflict(ToolCallAlreadyResolvedError)
NO_PENDING_TOOL_CALL_SEQUENCE = Conflict(NoPendingToolCallSequenceError)
PENDING_TOOL_CALLS = Conflict(PendingToolCallsError, title="Pending tool calls exist")
SESSION_RUN_IN_PROGRESS = Conflict(
    RunInProgressError,
    code="session_run_in_progress",
    title="Session is already running",
)
SESSION_RUN_INTERRUPTED = Unavailable(
    RunInterruptedError,
    code="session_run_interrupted",
    title="The turn was interrupted",
)
SESSION_RUN_FAILED = Error(
    error=RunFailedError,
    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    code="session_run_failed",
    title="The turn failed",
)
NO_CURRENT_ASSISTANT_MESSAGE = Conflict(NoCurrentAssistantMessageError)
USER_CURATION_EVENT_NOT_FOUND = NotFound(
    UserCurationEventNotFoundError, title="Curation event not found"
)
USER_CURATION_EVENT_ALREADY_CONSUMED = Conflict(
    UserCurationEventAlreadyConsumedError, title="Curation event already consumed"
)
USER_CURATION_EVENT_MISSING_TRACK_YEAR = Conflict(
    UserCurationEventMissingTrackYearError, title="Curation event track year missing"
)
INVALID_SPOTIFY_TRACK_URI = Error(
    error=InvalidTrackUriError,
    status=status.HTTP_400_BAD_REQUEST,
    code="invalid_spotify_track_uri",
    title="Invalid Spotify track URI",
)
SPOTIFY_TRACK_NOT_FOUND = NotFound(TrackNotFoundError, code="spotify_track_not_found")
SPOTIFY_TRACK_YEAR_MISSING = Conflict(
    TrackYearMissingError,
    code="spotify_track_year_missing",
    title="Spotify track release year missing",
)
