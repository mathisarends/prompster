from fastapi_canon import Feature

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
    RunRow,
    SessionRow,
    ToolCallRow,
    ToolCallSequenceRow,
    UserMessageRow,
)
from backend.features.session.presentation import (
    router,
    run_jobs,
    streams_router,
)

feature = Feature(
    name="session",
    routers=[router, streams_router],
    providers=[SessionProvider, CheckpointProvider],
    tables=[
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
    ],
)

run_worker_jobs = (run_jobs,)
