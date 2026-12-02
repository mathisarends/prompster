from deck_pdf import SPOTIFY_COVER_HOSTS, DeckRenderer, HttpCoverArtLoader
from dishka import Provider, Scope, provide
from pydantic_ai.models import Model
from spotifyify import SpotifyClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from backend.features.llm.application import ChatModels
from backend.features.llm.domain import LLMRegistry
from backend.features.oauth_connections.application import GetSpotifyAccessToken
from backend.features.session.application import (
    ActiveSessionRunStore,
    Conversation,
    ExportPlaylistPdf,
    MessageAttachmentStore,
    PlaylistDeckGenerator,
    PlaylistMetadataGenerator,
    ResolveImageUrls,
    SessionRunner,
    SessionService,
    SessionSummaryQuery,
    SessionTitleGenerator,
    SpotifyExport,
    StashImage,
)
from backend.features.session.domain import SessionRepository
from backend.features.session.infrastructure.active_run_store import (
    SqlActiveSessionRunStore,
)
from backend.features.session.infrastructure.agent_input import BuildAgentInput
from backend.features.session.infrastructure.attachments import (
    StorageMessageAttachmentStore,
)
from backend.features.session.infrastructure.checkpoints import (
    SqlAgentCheckpointStore,
)
from backend.features.session.infrastructure.deck_pdf import (
    PdfPlaylistDeckGenerator,
)
from backend.features.session.infrastructure.metadata import (
    LLMPlaylistMetadataGenerator,
)
from backend.features.session.infrastructure.repository import SqlSessionRepository
from backend.features.session.infrastructure.runner import (
    AgentRuntimeRegistry,
    AgentSessionRunner,
)
from backend.features.session.infrastructure.summary import (
    SqlSessionSummaryQuery,
)
from backend.features.session.infrastructure.titles import (
    LLMSessionTitleGenerator,
)
from backend.features.spotify.application import SpotifyPlaylistCreator
from backend.features.user.domain import UserRepository
from backend.shared.storage import ObjectStorage


class SessionProvider(Provider):
    @provide(scope=Scope.APP)
    def provide_session_title_generator(
        self,
        llm: Model,
    ) -> SessionTitleGenerator:
        return LLMSessionTitleGenerator(llm=llm)

    @provide(scope=Scope.APP)
    def provide_message_attachment_store(
        self,
        storage_backend: ObjectStorage,
    ) -> MessageAttachmentStore:
        return StorageMessageAttachmentStore(storage_backend=storage_backend)

    @provide(scope=Scope.APP)
    def provide_build_agent_input(
        self,
        message_attachment_store: MessageAttachmentStore,
    ) -> BuildAgentInput:
        return BuildAgentInput(message_attachment_store=message_attachment_store)

    @provide(scope=Scope.APP)
    def provide_agent_checkpoint_store(
        self,
        session_factory: async_sessionmaker[AsyncSession],
    ) -> SqlAgentCheckpointStore:
        return SqlAgentCheckpointStore(session_factory=session_factory)

    @provide(scope=Scope.APP)
    def provide_active_session_run_store(
        self,
        session_factory: async_sessionmaker[AsyncSession],
    ) -> ActiveSessionRunStore:
        return SqlActiveSessionRunStore(session_factory=session_factory)

    @provide(scope=Scope.APP)
    def provide_agent_runtime_registry(self) -> AgentRuntimeRegistry:
        return AgentRuntimeRegistry()

    @provide(scope=Scope.APP)
    def provide_session_runner(
        self,
        llm: Model,
        chat_models: ChatModels,
        spotify: SpotifyClient,
        input_builder: BuildAgentInput,
        checkpoints: SqlAgentCheckpointStore,
        *,
        active_runs: ActiveSessionRunStore,
        runtime_registry: AgentRuntimeRegistry,
        llm_registry: LLMRegistry,
    ) -> SessionRunner:
        return AgentSessionRunner(
            llm=llm,
            chat_models=chat_models,
            spotify=spotify,
            input_builder=input_builder,
            checkpoints=checkpoints,
            active_runs=active_runs,
            runtime_registry=runtime_registry,
            llm_registry=llm_registry,
        )

    @provide(scope=Scope.REQUEST)
    def provide_session_repository(self, session: AsyncSession) -> SessionRepository:
        return SqlSessionRepository(session=session)

    @provide(scope=Scope.REQUEST)
    def provide_session_summary_query(
        self,
        session: AsyncSession,
    ) -> SessionSummaryQuery:
        return SqlSessionSummaryQuery(session=session)

    @provide(scope=Scope.REQUEST)
    def provide_session_service(
        self,
        session_repository: SessionRepository,
        session_summary_query: SessionSummaryQuery,
        message_attachment_store: MessageAttachmentStore,
    ) -> SessionService:
        return SessionService(
            session_repository=session_repository,
            session_summary_query=session_summary_query,
            message_attachment_store=message_attachment_store,
        )

    @provide(scope=Scope.REQUEST)
    def provide_stash_image(
        self,
        message_attachment_store: MessageAttachmentStore,
    ) -> StashImage:
        return StashImage(
            message_attachment_store=message_attachment_store,
        )

    @provide(scope=Scope.REQUEST)
    def provide_resolve_image_urls(
        self,
        message_attachment_store: MessageAttachmentStore,
    ) -> ResolveImageUrls:
        return ResolveImageUrls(
            message_attachment_store=message_attachment_store,
        )

    @provide(scope=Scope.REQUEST)
    def provide_conversation(
        self,
        session_repository: SessionRepository,
        runner: SessionRunner,
        message_attachment_store: MessageAttachmentStore,
        title_generator: SessionTitleGenerator,
    ) -> Conversation:
        return Conversation(
            session_repository=session_repository,
            runner=runner,
            message_attachment_store=message_attachment_store,
            title_generator=title_generator,
        )

    @provide(scope=Scope.REQUEST)
    def provide_export_playlist_pdf(
        self,
        session_repository: SessionRepository,
        playlist_deck_generator: PlaylistDeckGenerator,
        storage_backend: ObjectStorage,
    ) -> ExportPlaylistPdf:
        return ExportPlaylistPdf(
            session_repository=session_repository,
            playlist_deck_generator=playlist_deck_generator,
            storage_backend=storage_backend,
        )

    @provide(scope=Scope.APP)
    def provide_playlist_deck_generator(self) -> PlaylistDeckGenerator:
        cover_art_loader = HttpCoverArtLoader(SPOTIFY_COVER_HOSTS)
        renderer = DeckRenderer(cover_art_loader)
        return PdfPlaylistDeckGenerator(renderer=renderer)

    @provide(scope=Scope.APP)
    def provide_playlist_metadata_generator(
        self,
        llm: Model,
    ) -> PlaylistMetadataGenerator:
        return LLMPlaylistMetadataGenerator(llm=llm)

    @provide(scope=Scope.REQUEST)
    def provide_spotify_export(
        self,
        session_repository: SessionRepository,
        user_repository: UserRepository,
        metadata_generator: PlaylistMetadataGenerator,
        spotify_playlist_creator: SpotifyPlaylistCreator,
        get_spotify_access_token: GetSpotifyAccessToken,
    ) -> SpotifyExport:
        return SpotifyExport(
            session_repository=session_repository,
            user_repository=user_repository,
            metadata_generator=metadata_generator,
            spotify_playlist_creator=spotify_playlist_creator,
            get_spotify_access_token=get_spotify_access_token,
        )
