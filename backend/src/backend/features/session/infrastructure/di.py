from dishka import AsyncContainer, Provider, Scope, provide
from fastapi_canon import Scoped, ServiceScope
from pydantic_ai.models import Model
from spotifyify import SpotifyClient
from sqlalchemy.ext.asyncio import AsyncSession

from backend.features.llm.application import ChatModels
from backend.features.llm.domain import LLMRegistry
from backend.features.oauth_connections.application import GetSpotifyAccessToken
from backend.features.session.application import (
    ActiveRuns,
    AddSpotifyTrack,
    Conversation,
    ExportPlaylistPdf,
    MessageAttachmentStore,
    PlaylistDeckGenerator,
    PlaylistMetadataGenerator,
    ResolveImageUrls,
    Runner,
    Sessions,
    SpotifyExport,
    StashImage,
    SummaryQuery,
    TitleGenerator,
)
from backend.features.session.domain import SessionRepository
from backend.features.session.infrastructure.agent_io.input import BuildAgentInput
from backend.features.session.infrastructure.attachments import (
    StorageMessageAttachmentStore,
)
from backend.features.session.infrastructure.checkpoints import (
    LoadAgentCheckpoint,
    SaveAgentCheckpoint,
)
from backend.features.session.infrastructure.deck_pdf import (
    PdfPlaylistDeckGenerator,
)
from backend.features.session.infrastructure.metadata import (
    LLMPlaylistMetadataGenerator,
)
from backend.features.session.infrastructure.repository import SqlSessionRepository
from backend.features.session.infrastructure.runner import AgentRunner
from backend.features.session.infrastructure.summary import (
    SqlSummaryQuery,
)
from backend.features.session.infrastructure.titles import (
    LLMTitleGenerator,
)
from backend.features.spotify.application import SpotifyPlaylistCreator
from backend.features.user.domain import UserRepository
from backend.shared.storage import ObjectStorage
from deck_pdf import SPOTIFY_COVER_HOSTS, DeckRenderer, HttpCoverArtLoader


class CheckpointProvider(Provider):
    scope = Scope.REQUEST
    load = provide(LoadAgentCheckpoint)
    save = provide(SaveAgentCheckpoint)


class SessionProvider(Provider):
    add_spotify_track = provide(AddSpotifyTrack, scope=Scope.REQUEST)

    @provide(scope=Scope.APP)
    def provide_session_title_generator(
        self,
        llm: Model,
    ) -> TitleGenerator:
        return LLMTitleGenerator(llm=llm)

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
    def provide_active_runs(self) -> ActiveRuns:
        return ActiveRuns()

    @provide(scope=Scope.APP)
    def provide_session_runner(
        self,
        llm: Model,
        chat_models: ChatModels,
        spotify: SpotifyClient,
        *,
        input_builder: BuildAgentInput,
        load_checkpoint: Scoped[LoadAgentCheckpoint],
        save_checkpoint: Scoped[SaveAgentCheckpoint],
        llm_registry: LLMRegistry,
    ) -> Runner:
        return AgentRunner(
            llm=llm,
            chat_models=chat_models,
            spotify=spotify,
            input_builder=input_builder,
            load_checkpoint=load_checkpoint,
            save_checkpoint=save_checkpoint,
            llm_registry=llm_registry,
        )

    @provide(scope=Scope.REQUEST)
    def provide_session_repository(self, session: AsyncSession) -> SessionRepository:
        return SqlSessionRepository(session=session)

    @provide(scope=Scope.APP)
    def provide_session_scope(
        self, container: AsyncContainer
    ) -> ServiceScope[SessionRepository]:
        return ServiceScope(container, SessionRepository)

    @provide(scope=Scope.APP)
    def provide_user_scope(
        self, container: AsyncContainer
    ) -> ServiceScope[UserRepository]:
        return ServiceScope(container, UserRepository)

    @provide(scope=Scope.REQUEST)
    def provide_session_summary_query(
        self,
        session: AsyncSession,
    ) -> SummaryQuery:
        return SqlSummaryQuery(session=session)

    @provide(scope=Scope.REQUEST)
    def provide_session_service(
        self,
        session_repository: SessionRepository,
        session_summary_query: SummaryQuery,
        message_attachment_store: MessageAttachmentStore,
    ) -> Sessions:
        return Sessions(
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
        sessions: ServiceScope[SessionRepository],
        runner: Runner,
        active_runs: ActiveRuns,
        *,
        message_attachment_store: MessageAttachmentStore,
        title_generator: TitleGenerator,
    ) -> Conversation:
        return Conversation(
            sessions=sessions,
            runner=runner,
            active_runs=active_runs,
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
        sessions: ServiceScope[SessionRepository],
        users: ServiceScope[UserRepository],
        metadata_generator: PlaylistMetadataGenerator,
        *,
        spotify_playlist_creator: SpotifyPlaylistCreator,
        get_spotify_access_token: Scoped[GetSpotifyAccessToken],
    ) -> SpotifyExport:
        return SpotifyExport(
            sessions=sessions,
            users=users,
            metadata_generator=metadata_generator,
            spotify_playlist_creator=spotify_playlist_creator,
            get_spotify_access_token=get_spotify_access_token,
        )
