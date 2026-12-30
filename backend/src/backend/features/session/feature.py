from fastapi_canon import Feature, Worker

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
    close_abandoned_runs,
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

run_worker = Worker(
    "runner",
    background=[run_jobs],
    grace_seconds=run_jobs.settings.grace_seconds,
)

routine_jobs = (close_abandoned_runs,)
