from dishka import AsyncContainer, Provider, Scope, provide
from fastapi_canon import Scoped, ServiceScope
from pydantic_ai.models import Model
from spotifyify import SpotifyClient

from backend.features.llm.application import ChatModels
from backend.features.llm.domain import LLMRegistry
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
from backend.features.user.domain import UserRepository
from deck_pdf import SPOTIFY_COVER_HOSTS, DeckRenderer, HttpCoverArtLoader


class CheckpointProvider(Provider):
    scope = Scope.REQUEST
    load = provide(LoadAgentCheckpoint)
    save = provide(SaveAgentCheckpoint)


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

    @provide(scope=Scope.APP)
    def provide_playlist_deck_generator(self) -> PlaylistDeckGenerator:
        cover_art_loader = HttpCoverArtLoader(SPOTIFY_COVER_HOSTS)
        renderer = DeckRenderer(cover_art_loader)
        return PdfPlaylistDeckGenerator(renderer=renderer)
