from collections.abc import AsyncGenerator, Sequence
from contextlib import AsyncExitStack
from enum import StrEnum
from pathlib import Path
from typing import Self

from harnessed import (
    Agent as HarnessedAgent,
    Compaction,
    Context,
    FinalStepPolicy,
    Limits,
    Plugin,
    ReActLoop,
    Session as HarnessedSession,
    SessionStatus,
)
from harnessed.context import at_ratio
from harnessed.models import ToolCall, UserMessage
from harnessed.models.pydantic_ai import PydanticAIModel
from harnessed.plugins import FileTools, ShellTools
from pydantic_ai.models import Model

from agent.activity import tool_activity
from agent.conversation import (
    AgentCheckpoint,
    CheckpointStore,
    CommitSink,
    InputImage,
    ReplyPlugin,
    UserEvent,
    WithoutSkillTools,
    user_input,
)
from agent.deck import Deck, DeckPlugin, DeckStore
from agent.events import AGENT_EVENT_TYPES, AgentEvent
from agent.onboarding import OnboardingPlugin
from agent.prompts import read_prompt
from agent.research import ResearchPlugin, Spotify
from agent.review import ReviewPlugin
from agent.workspace import Workspace, WorkspaceFiles, WorkspaceSeed


class Phase(StrEnum):
    ONBOARDING = "onboarding"
    BUILD = "build"


_PACKAGE = Path(__file__).parent
_INSTRUCTIONS = _PACKAGE / "instructions.md"
_COMPACTION_PROMPT = _PACKAGE / "conversation" / "compaction.md"
_COMPACTION_KEEP_LAST_STEPS = 3
_DEFAULT_CONTEXT_WINDOW = 272_000
_MAX_STEPS = {Phase.ONBOARDING: 6, Phase.BUILD: 48}
_TOOL_TIMEOUT_SECONDS = 90.0
_MAX_PARALLEL_TOOLS = 4
_MAX_TOOL_OUTPUT_CHARS = 24_000
_EVENTS_BUFFERED_FOR_SLOW_CONSUMERS = 1024


class Agent:
    def __init__(
        self,
        llm: Model,
        *,
        phase: Phase = Phase.ONBOARDING,
        deck: Deck | None = None,
        spotify: Spotify | None = None,
        max_deck_tracks: int = 50,
        max_input_tokens: int | None = None,
        compaction_threshold: float = 0.8,
        checkpoint: AgentCheckpoint | None = None,
        on_commit: CommitSink | None = None,
        session_id: str | None = None,
        fallback_transcript: str | None = None,
        workspace: Workspace | None = None,
    ) -> None:
        self._phase = phase
        self._workspace = workspace
        self._store = DeckStore(deck, max_tracks=max_deck_tracks)
        self._spotify = spotify if spotify is not None else Spotify()
        self._checkpoint = checkpoint
        self._on_commit = on_commit
        self._session_id = session_id
        self._fallback_transcript = fallback_transcript
        context_window = (
            max_input_tokens
            if max_input_tokens is not None
            else _DEFAULT_CONTEXT_WINDOW
        )
        self._agent = HarnessedAgent(
            model=PydanticAIModel(llm, context_window=context_window),
            instructions=read_prompt(_INSTRUCTIONS),
            context=Context(
                max_tool_output_chars=_MAX_TOOL_OUTPUT_CHARS,
                compaction=Compaction(
                    trigger=at_ratio(compaction_threshold),
                    prompt=read_prompt(_COMPACTION_PROMPT),
                    keep_last_steps=_COMPACTION_KEEP_LAST_STEPS,
                ),
            ),
            loop=ReActLoop(
                tool_timeout_seconds=_TOOL_TIMEOUT_SECONDS,
                max_parallel_tools=_MAX_PARALLEL_TOOLS,
                error_formatter=_tool_error_for_model,
            ),
            limits=Limits(
                max_steps=_MAX_STEPS[phase], final_step=FinalStepPolicy.SUMMARIZE
            ),
            plugins=self._plugins_of_phase(),
        )
        self._exit_stack = AsyncExitStack()
        self._session: HarnessedSession | None = None

    async def __aenter__(self) -> Self:
        try:
            await self._open()
        except BaseException:
            await self.__aexit__()
            raise
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        self._session = None
        await self._exit_stack.aclose()

    @property
    def phase(self) -> Phase:
        return self._phase

    @property
    def deck(self) -> Deck | None:
        return self._store.deck

    @property
    def status(self) -> SessionStatus:
        return self._live.status

    async def stream(
        self,
        text: str = "",
        *,
        images: Sequence[InputImage] = (),
        curation_events: Sequence[UserEvent] = (),
    ) -> AsyncGenerator[AgentEvent]:
        message = user_input(text, images=images, curation_events=curation_events)
        async with self._live.stream(
            message, buffer_size=_EVENTS_BUFFERED_FOR_SLOW_CONSUMERS
        ) as run:
            async for item in run:
                if isinstance(item, AGENT_EVENT_TYPES):
                    yield item

    async def pause_after_current_step(self) -> None:
        await self._live.pause()

    async def resume(self) -> None:
        await self._live.resume()

    async def stop_after_current_step(self) -> None:
        await self._live.stop()

    async def abort(self) -> None:
        await self._live.abort()

    @property
    def _live(self) -> HarnessedSession:
        if self._session is None:
            raise RuntimeError("Open the agent with 'async with' first.")
        return self._session

    async def _open(self) -> None:
        stack = self._exit_stack
        await stack.enter_async_context(self._spotify)
        checkpoint = self._checkpoint
        needs_import = checkpoint is not None and not checkpoint.can_reopen
        reopened_session_id = checkpoint.session_id if checkpoint else None
        self._session = session = await stack.enter_async_context(
            self._agent.session(
                state=checkpoint.imported_state() if needs_import else None,
                id=self._session_id or reopened_session_id,
                store=CheckpointStore(self._on_commit, checkpoint),
            )
        )
        turn_was_interrupted = session.status is SessionStatus.PAUSED
        if turn_was_interrupted:
            await session.abort()
        elif checkpoint is None and self._fallback_transcript:
            await session.append_message(UserMessage(self._fallback_transcript))

    def _plugins_of_phase(self) -> list[Plugin]:
        if self._phase is Phase.ONBOARDING:
            capabilities: list[Plugin] = [OnboardingPlugin()]
        else:
            capabilities = [
                *tool_activity(),
                ResearchPlugin(self._spotify),
                DeckPlugin(self._store),
                ReviewPlugin(self._store),
                *self._workspace_plugins(),
            ]
        return [*capabilities, WithoutSkillTools(), ReplyPlugin()]

    def _workspace_plugins(self) -> list[Plugin]:
        workspace = self._workspace
        if workspace is None:
            return []
        seed = WorkspaceSeed(self._store, archive=workspace.archive)
        files = WorkspaceFiles(
            self._store,
            restores_archive=workspace.archive is not None,
            on_archive=workspace.on_archive,
        )
        return [seed, workspace.sandbox, files, ShellTools(), FileTools()]


def _tool_error_for_model(_call: ToolCall, error: Exception) -> str:
    return f"Error: {error}"
