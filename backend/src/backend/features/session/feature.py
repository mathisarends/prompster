from fastapi_canon import Feature
from fastapi_canon.integrations import FeatureIntegrations

from backend.features.session.infrastructure.di import (
    CheckpointProvider,
    SessionProvider,
)
from backend.features.session.infrastructure.orm import (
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
    router,
    session_socket,
)

feature = Feature(
    name="session",
    routers=[router],
    sockets=[session_socket],
    errors=SESSION_ERRORS,
    providers=[SessionProvider, CheckpointProvider],
    integrations=FeatureIntegrations(
        tables=[
            SessionRow,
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
        ]
    ),
)
