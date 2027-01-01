import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import cast
from uuid import UUID

import pytest
from doubles.runs import InMemoryRunInbox
from doubles.scopes import scoped
from doubles.sessions import FakeMessageAttachmentStore, FakeSessionRepository
from pydantic_ai.messages import ModelMessage, ModelRequest, UserPromptPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from spotifyify import SpotifyClient

from agent import AgentCheckpoint, AgentCommit, Phase as AgentPhase
from backend.features.llm.application import ChatModels
from backend.features.llm.domain import LLMConfig, LLMProvider, LLMRegistry
from backend.features.session.application import (
    ActiveRun,
    Run,
    RunCommand,
    RunKind,
    Runner,
    RunnerAssistantMessage,
    RunnerAssistantMessageChunk,
    RunnerCancelled,
    RunnerEvent,
    TitleGenerator,
    Turn,
)
from backend.features.session.domain import (
    Phase,
    Session,
    SessionRepository,
    UserCurationEvent,
    UserCurationEventType,
)
from backend.features.session.infrastructure.agent_io.input import BuildAgentInput
from backend.features.session.infrastructure.checkpoints import AgentCheckpoints
from backend.features.session.infrastructure.runner import AgentRunner
from backend.features.session.infrastructure.workspaces import AgentWorkspaces
from backend.shared.storage import ObjectStorage

_TEST_TIME = datetime(2024, 1, 1, tzinfo=UTC)


class _EmptyRunner(Runner):
    async def run(
        self,
        *,
        session: Session,
        run: ActiveRun,
        model_id: str | None = None,
    ) -> AsyncIterator[RunnerEvent]:
        if False:
            yield


class _TitleGeneratorStub(TitleGenerator):
    async def generate(self, initial_prompt: str) -> str:
        return "Deck"


class _CancelledRunner(Runner):
    async def run(
        self,
        *,
        session: Session,
        run: ActiveRun,
        model_id: str | None = None,
    ) -> AsyncIterator[RunnerEvent]:
        yield RunnerCancelled()


class TestAgentPhaseMapping:
    @pytest.mark.parametrize("phase", list(Phase))
    def test_agent_understands_every_persisted_session_phase(
        self, phase: Phase
    ) -> None:
        assert AgentPhase(phase).value == phase.value


def _turn_of(session: Session, runner: Runner) -> Turn:
    return Turn(
        sessions=scoped(SessionRepository, FakeSessionRepository(session)),
        runner=runner,
        inbox=InMemoryRunInbox(),
        title_generator=_TitleGeneratorStub(),
    )


def _message_run(session: Session) -> Run:
    return Run(id=UUID(int=900), session_id=session.id, kind=RunKind.MESSAGE)


class TestTurnConsumesCurationEvents:
    def test_turn_consumes_user_curation_events_after_runner(self) -> None:
        user_id = UUID(int=9)
        event = UserCurationEvent.create(
            event_type=UserCurationEventType.TRACK_ADDED,
            track_id=UUID(int=10),
            track_title="Umbrella",
            track_artist="Rihanna",
        )
        session = Session.restore(
            id=UUID(int=11),
            created_at=_TEST_TIME,
            title="Deck",
            entries=[],
            owner_id=user_id,
            user_curation_events=[event],
        )
        session.add_user_message("weiter")
        turn = _turn_of(session, _EmptyRunner())

        async def run() -> None:
            async for _ in turn.events(_message_run(session)):
                pass

        asyncio.run(run())

        assert event.consumed is True

    def test_turn_does_not_consume_user_curation_events_when_cancelled(
        self,
    ) -> None:
        user_id = UUID(int=12)
        event = UserCurationEvent.create(
            event_type=UserCurationEventType.TRACK_ADDED,
            track_id=UUID(int=13),
            track_title="Umbrella",
            track_artist="Rihanna",
        )
        session = Session.restore(
            id=UUID(int=14),
            created_at=_TEST_TIME,
            title="Deck",
            entries=[],
            owner_id=user_id,
            user_curation_events=[event],
        )
        session.add_user_message("weiter")
        turn = _turn_of(session, _CancelledRunner())

        async def run() -> None:
            async for _ in turn.events(_message_run(session)):
                pass

        asyncio.run(run())

        assert event.consumed is False


class _MemoryCheckpoints:
    def __init__(self) -> None:
        self.checkpoint: AgentCheckpoint | None = None

    async def load(self, session_id: UUID) -> AgentCheckpoint | None:
        return self.checkpoint

    async def save(self, session_id: UUID, commit: AgentCommit) -> None:
        state = commit.state
        if state is None:
            assert self.checkpoint is not None
            state = self.checkpoint.state
        self.checkpoint = AgentCheckpoint(state=state, execution=commit.execution)


class _SpotifyHttp:
    async def open(self) -> None:
        return None


def _replying_model(prompts: list[list[str]], reply: str) -> FunctionModel:
    async def stream(
        messages: list[ModelMessage], _info: AgentInfo
    ) -> AsyncIterator[str]:
        prompts.append(
            [
                str(part.content)
                for message in messages
                if isinstance(message, ModelRequest)
                for part in message.parts
                if isinstance(part, UserPromptPart)
            ]
        )
        yield reply

    return FunctionModel(stream_function=stream, model_name="scripted")


def _runner(llm: FunctionModel, checkpoints: _MemoryCheckpoints) -> AgentRunner:
    return AgentRunner(
        llm=llm,
        chat_models=cast(ChatModels, None),
        spotify=cast(SpotifyClient, SimpleNamespace(http=_SpotifyHttp())),
        input_builder=BuildAgentInput(FakeMessageAttachmentStore()),
        checkpoints=scoped(AgentCheckpoints, checkpoints),
        llm_registry=_scripted_registry(),
        workspaces=AgentWorkspaces(cast(ObjectStorage, None), image=None),
    )


def _scripted_registry() -> LLMRegistry:
    config = LLMConfig.model_validate(
        {
            "version": 2,
            "default": "scripted",
            "models": {
                "scripted": {
                    "input_token_limit": 272_000,
                    "temperature": False,
                    "reasoning_effort": {"supported": []},
                }
            },
            "offerings": [
                {
                    "id": "scripted",
                    "model": "scripted",
                    "provider": "openai",
                    "label": "Scripted",
                    "profile": "test",
                }
            ],
        }
    )
    return LLMRegistry(config, providers_with_credentials=frozenset(LLMProvider))


def _endless_model() -> FunctionModel:
    async def stream(
        _messages: list[ModelMessage], _info: AgentInfo
    ) -> AsyncIterator[str]:
        yield "Moment"
        await asyncio.Event().wait()

    return FunctionModel(stream_function=stream, model_name="scripted")


async def _run(runner: AgentRunner, session: Session) -> list[object]:
    run = ActiveRun(_message_run(session), InMemoryRunInbox())
    return [event async for event in runner.run(session=session, run=run)]


class TestAgentRunner:
    def test_next_run_continues_from_the_saved_checkpoint(self) -> None:
        checkpoints = _MemoryCheckpoints()
        prompts: list[list[str]] = []
        session = Session.create(title="Deck", owner_id=UUID(int=20))
        session.add_user_message("Hallo")

        first = asyncio.run(
            _run(_runner(_replying_model(prompts, "Hi"), checkpoints), session)
        )
        session.add_assistant_message("Hi")
        session.add_user_message("Weiter")
        asyncio.run(_run(_runner(_replying_model(prompts, "Ok"), checkpoints), session))

        assert RunnerAssistantMessage(content="Hi") in first
        assert checkpoints.checkpoint is not None
        assert prompts[1] == ["Hallo", "Weiter"]

    def test_stop_command_cancels_the_running_turn(self) -> None:
        events = asyncio.run(_send_after_first_chunk(RunCommand.STOP))

        assert events[-1] == RunnerCancelled()

    def test_stop_lands_while_a_pause_waits_for_an_endless_step(self) -> None:
        events = asyncio.run(_send_after_first_chunk(RunCommand.PAUSE, RunCommand.STOP))

        assert events[-1] == RunnerCancelled()


async def _send_after_first_chunk(*commands: RunCommand) -> list[RunnerEvent]:
    session = Session.create(title="Deck", owner_id=UUID(int=21))
    session.add_user_message("Hallo")
    runner = _runner(_endless_model(), _MemoryCheckpoints())
    inbox = InMemoryRunInbox()
    queued = _message_run(session)
    run = ActiveRun(queued, inbox)
    events: list[RunnerEvent] = []
    async with asyncio.timeout(5):
        async for event in runner.run(session=session, run=run):
            events.append(event)
            if isinstance(event, RunnerAssistantMessageChunk):
                for command in commands:
                    await inbox.send(queued.key, command)
    return events
