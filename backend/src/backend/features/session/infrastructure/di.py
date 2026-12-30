from datetime import timedelta

from dishka import Provider, Scope, provide

from backend.features.session.application import (
    MessageAttachmentStore,
    PlaylistDeckGenerator,
    PlaylistMetadataGenerator,
    RunFeed,
    RunInbox,
    Runner,
    RunQueue,
    RunQueued,
    RunSignal,
    RunWorkerOptions,
    SpotifyExport,
    SummaryQuery,
    TitleGenerator,
    Turns,
)
from backend.features.session.domain import SessionRepository
from backend.features.session.infrastructure.agent_io.input import BuildAgentInput
from backend.features.session.infrastructure.attachments import (
    StorageMessageAttachmentStore,
)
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
from backend.shared.storage import ObjectStorage
from deck_pdf import SPOTIFY_COVER_HOSTS, DeckRenderer, HttpCoverArtLoader


class SessionProvider(Provider):
    session_repository = provide(
        SqlSessionRepository, provides=SessionRepository, scope=Scope.REQUEST
    )
    run_queue = provide(SqlRunQueue, provides=RunQueue, scope=Scope.REQUEST)
    run_feed = provide(StreamRunFeed, provides=RunFeed, scope=Scope.APP)
    run_inbox = provide(StreamRunInbox, provides=RunInbox, scope=Scope.APP)
    run_signal = provide(StreamRunSignal, provides=RunSignal, scope=Scope.APP)
    message_attachment_store = provide(
        StorageMessageAttachmentStore, provides=MessageAttachmentStore, scope=Scope.APP
    )


class SessionApiProvider(Provider):
    session_summary_query = provide(
        SqlSummaryQuery, provides=SummaryQuery, scope=Scope.REQUEST
    )
    playlist_metadata_generator = provide(
        LLMPlaylistMetadataGenerator,
        provides=PlaylistMetadataGenerator,
        scope=Scope.APP,
    )
    spotify_export = provide(SpotifyExport, scope=Scope.APP)
    turns = provide(Turns, scope=Scope.APP)

    @provide(scope=Scope.APP)
    def provide_playlist_deck_generator(self) -> PlaylistDeckGenerator:
        cover_art_loader = HttpCoverArtLoader(SPOTIFY_COVER_HOSTS)
        renderer = DeckRenderer(cover_art_loader)
        return PdfPlaylistDeckGenerator(renderer=renderer)


class TurnProvider(Provider):
    session_title_generator = provide(
        LLMTitleGenerator, provides=TitleGenerator, scope=Scope.APP
    )
    build_agent_input = provide(BuildAgentInput, scope=Scope.APP)
    session_runner = provide(AgentRunner, provides=Runner, scope=Scope.APP)
    run_queued = provide(RunQueued, scope=Scope.APP)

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
            grace=timedelta(seconds=settings.run_worker_grace_seconds),
            lease_seconds=settings.run_worker_lease_seconds,
        )
