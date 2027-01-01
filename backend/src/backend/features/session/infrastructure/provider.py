from dishka import Provider, Scope, alias, provide
from fastapi_canon import Scoped

from backend.features.oauth_connections.application import GetSpotifyAccessToken
from backend.features.session.application import (
    AbandonedRuns,
    AddSpotifyTrack,
    Conversation,
    ExecuteRun,
    ExportPlaylistPdf,
    MessageAttachmentStore,
    PlaylistDeckGenerator,
    PlaylistMetadataGenerator,
    ResolveImageUrls,
    RunFeed,
    RunInbox,
    Runner,
    RunQueue,
    RunQueued,
    RunSignal,
    RunWorkerOptions,
    Sessions,
    SpotifyExport,
    StashImage,
    SummaryQuery,
    TitleGenerator,
    Turn,
    Turns,
)
from backend.features.session.domain import SessionRepository
from backend.features.session.infrastructure.agent_io.input import BuildAgentInput
from backend.features.session.infrastructure.attachments import (
    StorageMessageAttachmentStore,
)
from backend.features.session.infrastructure.checkpoints import AgentCheckpoints
from backend.features.session.infrastructure.deck_pdf import (
    PdfPlaylistDeckGenerator,
)
from backend.features.session.infrastructure.metadata import (
    LLMPlaylistMetadataGenerator,
)
from backend.features.session.infrastructure.repository import SqlSessionRepository
from backend.features.session.infrastructure.runner import AgentRunner
from backend.features.session.infrastructure.runs.queue import SqlRunQueue
from backend.features.session.infrastructure.runs.streams import (
    StreamRunFeed,
    StreamRunInbox,
    StreamRunSignal,
)
from backend.features.session.infrastructure.settings import (
    AgentWorkspaceSettings,
    RunWorkerSettings,
)
from backend.features.session.infrastructure.summary import (
    SqlSummaryQuery,
)
from backend.features.session.infrastructure.titles import (
    LLMTitleGenerator,
)
from backend.features.session.infrastructure.workspaces import AgentWorkspaces
from backend.features.user.domain import UserRepository
from backend.shared.scopes import UnitOfWork
from backend.shared.storage import ObjectStorage
from deck_pdf import SPOTIFY_COVER_HOSTS, DeckRenderer, HttpCoverArtLoader


class CheckpointProvider(Provider):
    checkpoints = provide(AgentCheckpoints, scope=Scope.REQUEST)


class UnitOfWorkProvider(Provider):
    sessions = alias(
        source=Scoped[SessionRepository], provides=UnitOfWork[SessionRepository]
    )
    users = alias(source=Scoped[UserRepository], provides=UnitOfWork[UserRepository])
    spotify_access_tokens = alias(
        source=Scoped[GetSpotifyAccessToken], provides=UnitOfWork[GetSpotifyAccessToken]
    )
    conversations = alias(
        source=Scoped[Conversation], provides=UnitOfWork[Conversation]
    )
    runs = alias(source=Scoped[RunQueue], provides=UnitOfWork[RunQueue])
    turns = alias(source=Scoped[Turn], provides=UnitOfWork[Turn])


class SessionProvider(Provider):
    add_spotify_track = provide(AddSpotifyTrack, scope=Scope.REQUEST)
    session_title_generator = provide(
        LLMTitleGenerator, provides=TitleGenerator, scope=Scope.APP
    )
    message_attachment_store = provide(
        StorageMessageAttachmentStore, provides=MessageAttachmentStore, scope=Scope.APP
    )
    build_agent_input = provide(BuildAgentInput, scope=Scope.APP)
    session_repository = provide(
        SqlSessionRepository, provides=SessionRepository, scope=Scope.REQUEST
    )
    session_summary_query = provide(
        SqlSummaryQuery, provides=SummaryQuery, scope=Scope.REQUEST
    )
    sessions = provide(Sessions, scope=Scope.REQUEST)
    stash_image = provide(StashImage, scope=Scope.REQUEST)
    resolve_image_urls = provide(ResolveImageUrls, scope=Scope.REQUEST)
    conversation = provide(Conversation, scope=Scope.REQUEST)
    export_playlist_pdf = provide(ExportPlaylistPdf, scope=Scope.REQUEST)
    playlist_metadata_generator = provide(
        LLMPlaylistMetadataGenerator,
        provides=PlaylistMetadataGenerator,
        scope=Scope.APP,
    )
    spotify_export = provide(SpotifyExport, scope=Scope.REQUEST)
    session_runner = provide(AgentRunner, provides=Runner, scope=Scope.APP)
    run_queue = provide(SqlRunQueue, provides=RunQueue, scope=Scope.REQUEST)
    run_feed = provide(StreamRunFeed, provides=RunFeed, scope=Scope.APP)
    run_inbox = provide(StreamRunInbox, provides=RunInbox, scope=Scope.APP)
    run_queued = provide(RunQueued, scope=Scope.APP)
    run_signal = provide(StreamRunSignal, provides=RunSignal, scope=Scope.APP)
    turns = provide(Turns, scope=Scope.APP)
    turn = provide(Turn, scope=Scope.APP)
    execute_run = provide(ExecuteRun, scope=Scope.APP)
    abandoned_runs = provide(AbandonedRuns, scope=Scope.REQUEST)

    @provide(scope=Scope.APP)
    def workspace_settings(self) -> AgentWorkspaceSettings:
        return AgentWorkspaceSettings()

    @provide(scope=Scope.APP)
    def worker_settings(self) -> RunWorkerSettings:
        return RunWorkerSettings()

    @provide(scope=Scope.APP)
    def provide_agent_workspaces(
        self, storage: ObjectStorage, settings: AgentWorkspaceSettings
    ) -> AgentWorkspaces:
        return AgentWorkspaces(storage, settings.agent_sandbox_image or None)

    @provide(scope=Scope.APP)
    def provide_run_worker_options(
        self, settings: RunWorkerSettings
    ) -> RunWorkerOptions:
        return RunWorkerOptions(
            concurrency=settings.run_worker_concurrency,
            grace_seconds=settings.run_worker_grace_seconds,
            lease_seconds=settings.run_worker_lease_seconds,
        )

    @provide(scope=Scope.APP)
    def provide_playlist_deck_generator(self) -> PlaylistDeckGenerator:
        cover_art_loader = HttpCoverArtLoader(SPOTIFY_COVER_HOSTS)
        renderer = DeckRenderer(cover_art_loader)
        return PdfPlaylistDeckGenerator(renderer=renderer)
