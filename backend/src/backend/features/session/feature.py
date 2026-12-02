from fastapi_canon import Feature
from fastapi_canon.integrations.database import Tables

from backend.features.session.infrastructure.di import SessionProvider
from backend.features.session.infrastructure.orm import (
    ActiveRunRow,
    AgentCheckpointRow,
    ArtistReferenceRow,
    AssistantMessageRow,
    CurationEventRow,
    ImageAttachmentRow,
    MessageAttachmentRow,
    OnboardingQuestionRow,
    PlaylistReferenceRow,
    PlaylistRow,
    PlaylistTrackRow,
    SessionRow,
    ToolCallRow,
    ToolCallSequenceRow,
    UserMessageRow,
)
from backend.features.session.presentation import (
    SESSION_ERRORS,
    image_attachment_router,
    router,
    session_rpc_router,
    session_schema_router,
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
            SessionRow,
            ActiveRunRow,
            AgentCheckpointRow,
            UserMessageRow,
            MessageAttachmentRow,
            ImageAttachmentRow,
            AssistantMessageRow,
            CurationEventRow,
            PlaylistReferenceRow,
            ArtistReferenceRow,
            ToolCallSequenceRow,
            ToolCallRow,
            OnboardingQuestionRow,
            PlaylistRow,
            PlaylistTrackRow,
        )
    ],
)
