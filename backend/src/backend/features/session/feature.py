from fastapi_canon import Feature
from fastapi_canon.integrations.database import Tables

from backend.features.session.infrastructure.models import (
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
    RunRow,
    SessionRow,
    ToolCallRow,
    ToolCallSequenceRow,
    UserMessageRow,
)
from backend.features.session.infrastructure.provider import (
    CheckpointProvider,
    SessionProvider,
    UnitOfWorkProvider,
)
from backend.features.session.presentation import (
    router,
    streams_router,
)

feature = Feature(
    name="session",
    routers=[router, streams_router],
    providers=[SessionProvider, CheckpointProvider, UnitOfWorkProvider],
    integrations=[
        Tables(
            SessionRow,
            AgentCheckpointRow,
            RunRow,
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
