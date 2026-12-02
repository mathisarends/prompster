from fastapi_canon import Feature
from fastapi_canon.integrations.database import Tables

from backend.features.session.infrastructure.di import SessionProvider
from backend.features.session.presentation import (
    SESSION_ERRORS,
    image_attachment_router,
    router,
    session_rpc_router,
    session_schema_router,
)
from backend.platform.database import (
    ActiveSessionRunModel,
    PlaylistTrackModel,
    SessionAgentCheckpointModel,
    SessionArtistReferenceModel,
    SessionAssistantMessageModel,
    SessionModel,
    SessionOnboardingQuestionModel,
    SessionPlaylistModel,
    SessionPlaylistReferenceModel,
    SessionToolCallModel,
    SessionToolCallSequenceModel,
    SessionUserCurationEventModel,
    SessionUserMessageAttachmentModel,
    SessionUserMessageImageAttachmentModel,
    SessionUserMessageModel,
)

feature = Feature(
    name="session",
    routers=[
        router,
        session_rpc_router,
        image_attachment_router,
        session_schema_router,
    ],
    errors=SESSION_ERRORS,
    providers=[SessionProvider],
    integrations=[
        Tables(
            SessionModel,
            ActiveSessionRunModel,
            SessionAgentCheckpointModel,
            SessionUserMessageModel,
            SessionUserMessageAttachmentModel,
            SessionUserMessageImageAttachmentModel,
            SessionAssistantMessageModel,
            SessionUserCurationEventModel,
            SessionPlaylistReferenceModel,
            SessionArtistReferenceModel,
            SessionToolCallSequenceModel,
            SessionToolCallModel,
            SessionOnboardingQuestionModel,
            SessionPlaylistModel,
            PlaylistTrackModel,
        )
    ],
)
