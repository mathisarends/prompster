import asyncio
import logging
from collections.abc import AsyncGenerator
from contextlib import aclosing, asynccontextmanager

from agent import Agent, AgentCommit, Deck, DeckTrack, Spotify
from agent import Phase as AgentPhase
from pydantic_ai.models import Model
from spotifyify import SpotifyClient

from backend.features.llm.application import ChatModels
from backend.features.llm.domain import LLMRegistry
from backend.features.session.application import (
    ActiveRun,
    RunCommand,
    Runner,
    RunnerEvent,
)
from backend.features.session.domain import MAX_PLAYLIST_TRACKS, Playlist, Session
from backend.features.session.infrastructure.agent_events import (
    AgentRunEventMapper,
)
from backend.features.session.infrastructure.agent_input import BuildAgentInput
from backend.features.session.infrastructure.checkpoints import (
    SqlAgentCheckpointStore,
)

logger = logging.getLogger(__name__)


class AgentRunner(Runner):
    """Runs the agent on its stored checkpoint and saves every commit back."""

    def __init__(
        self,
        llm: Model,
        chat_models: ChatModels,
        spotify: SpotifyClient,
        input_builder: BuildAgentInput,
        checkpoints: SqlAgentCheckpointStore,
        llm_registry: LLMRegistry,
    ) -> None:
        self._llm = llm
        self._chat_models = chat_models
        self._spotify = spotify
        self._input_builder = input_builder
        self._checkpoints = checkpoints
        self._llm_registry = llm_registry

    async def run(
        self,
        *,
        session: Session,
        run: ActiveRun,
        model_id: str | None = None,
    ) -> AsyncGenerator[RunnerEvent]:
        agent_input = await self._input_builder(session=session)
        agent = await self._create_agent(
            session=session, model_id=model_id, transcript=agent_input.transcript
        )
        mapper = AgentRunEventMapper()
        async with agent, _steered_by(run, agent):
            stream = agent.stream(
                agent_input.text,
                images=agent_input.images,
                curation_events=agent_input.curation_events,
            )
            async with aclosing(stream) as events:
                async for event in events:
                    for runner_event in mapper.map(event):
                        yield runner_event

    async def _create_agent(
        self,
        *,
        session: Session,
        model_id: str | None,
        transcript: str | None,
    ) -> Agent:
        llm = self._llm
        model_info = self._llm_registry.default_model
        if model_id is not None:
            model_info = self._llm_registry.get(model_id)
            llm = self._chat_models.get(model_info)

        checkpoint = await self._checkpoints.load(session_id=session.id)

        async def save(commit: AgentCommit) -> None:
            await self._checkpoints.save(session_id=session.id, commit=commit)

        return Agent(
            llm,
            phase=AgentPhase(session.phase),
            deck=_to_deck(session.playlist),
            spotify=Spotify(client=self._spotify),
            max_deck_tracks=MAX_PLAYLIST_TRACKS,
            max_input_tokens=model_info.input_token_limit,
            checkpoint=checkpoint,
            on_commit=save,
            session_id=str(session.id),
            transcript=transcript,
        )


@asynccontextmanager
async def _steered_by(run: ActiveRun, agent: Agent) -> AsyncGenerator[None]:
    """Applies the commands sent to ``run`` to ``agent`` until the turn ends.

    Every command gets its own task: a pause waits for the current step to end,
    and a stop sent meanwhile must not queue behind it. The tasks end with the
    turn, before the agent closes.
    """
    applying: set[asyncio.Task[None]] = set()

    def settle(task: asyncio.Task[None]) -> None:
        applying.discard(task)
        if not task.cancelled() and (error := task.exception()) is not None:
            logger.warning(
                "Could not apply a command to the run of session %s",
                run.session_id,
                exc_info=error,
            )

    async def receive() -> None:
        async for command in run.commands():
            task = asyncio.create_task(_apply(command, agent))
            applying.add(task)
            task.add_done_callback(settle)

    receiver = asyncio.create_task(receive())
    try:
        yield
    finally:
        tasks = (receiver, *applying)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def _apply(command: RunCommand, agent: Agent) -> None:
    match command:
        case RunCommand.STOP:
            await agent.abort()
        case RunCommand.PAUSE:
            await agent.pause()
        case RunCommand.RESUME:
            await agent.resume()


def _to_deck(playlist: Playlist | None) -> Deck | None:
    if playlist is None:
        return None
    return Deck(
        id=str(playlist.id),
        name=playlist.name or "Deck",
        tracks=tuple(
            DeckTrack(
                id=str(track.id),
                title=track.title,
                artist=track.artist,
                year=track.year,
                spotify_uri=track.spotify_uri,
                cover_url=track.cover_url,
            )
            for track in playlist.tracks
        ),
    )
