import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import cast
from uuid import UUID

import pytest
from agent import AgentCheckpoint, AgentCommit
from agent import Phase as AgentPhase
from pydantic_ai.messages import ModelMessage, ModelRequest, UserPromptPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from spotifyify import SpotifyClient

from backend.features.llm.application import ChatModels
from backend.features.llm.domain import (
    LLMConfig,
    LLMModelInfo,
    LLMRegistry,
    ModelPresentation,
)
from backend.features.session.application import (
    ActiveRun,
    ActiveRuns,
    Conversation,
    MessageAttachmentStore,
    RunCommand,
    Runner,
    RunnerAssistantMessage,
    RunnerAssistantMessageChunk,
    RunnerCancelled,
    RunnerEvent,
    StoredAttachment,
    TitleGenerator,
)
from backend.features.session.domain import (
    Phase,
    Session,
    SessionRepository,
    UserCurationEvent,
    UserCurationEventType,
)
from backend.features.session.infrastructure.agent_input import BuildAgentInput
from backend.features.session.infrastructure.checkpoints import (
    SqlAgentCheckpointStore,
)
from backend.features.session.infrastructure.runner import AgentRunner

_TEST_TIME = datetime(2024, 1, 1, tzinfo=UTC)


class _SessionRepositoryStub(SessionRepository):
    def __init__(self, session: Session) -> None:
        self.session = session
        self.save_count = 0

    async def get_by_id(self, session_id):
        return self.session

    async def save(self, *, session: Session) -> Session:
        self.save_count += 1
        self.session = session
        return session

    async def update(self, session_id, title):
        return self.session

    async def delete(self, session_id) -> None:
        return None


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


class _MessageAttachmentStoreStub(MessageAttachmentStore):
    async def save_stashed_image_attachment(
        self,
        *,
        user_id,
        attachment_id,
        file_name,
        content_type,
        content,
    ) -> StoredAttachment:
        return StoredAttachment(
            storage_key=f"users/{user_id}/stash/{attachment_id}.png",
            content_type=content_type,
            file_name=file_name,
            size_bytes=len(content),
        )

    async def promote_stashed_image_attachment(
        self,
        *,
        user_id,
        session_id,
        stash_storage_key: str,
    ) -> str:
        file_name = stash_storage_key.rsplit("/", 1)[-1]
        return f"users/{user_id}/chat/{session_id}/{file_name}"

    async def save_image_attachment(
        self,
        *,
        session_id,
        message_id,
        attachment_id,
        file_name,
        content_type,
        content,
    ) -> StoredAttachment:
        return StoredAttachment(
            storage_key=f"sessions/{session_id}/{attachment_id}",
            content_type=content_type,
            file_name=file_name,
            size_bytes=len(content),
        )

    async def save_uploaded_image_attachment(
        self,
        *,
        session_id,
        attachment_id,
        file_name,
        content_type,
        content,
    ) -> StoredAttachment:
        return StoredAttachment(
            storage_key=f"sessions/{session_id}/uploads/{attachment_id}.png",
            content_type=content_type,
            file_name=file_name,
            size_bytes=len(content),
        )

    async def exists(self, *, storage_key: str) -> bool:
        return True

    async def load_bytes(self, *, storage_key: str) -> bytes:
        return b""

    async def create_signed_url(
        self,
        *,
        storage_key: str,
        expires_in_seconds: int,
    ) -> str:
        return f"https://example.com/{storage_key}"

    async def delete_session_attachments(self, *, user_id, session_id) -> None:
        return None

    async def delete_user_attachments(self, *, user_id) -> None:
        return None

    async def delete_unreferenced_uploaded_image_attachments(
        self,
        *,
        session_id,
        referenced_storage_keys: set[str],
    ) -> None:
        return None


class TestAgentPhaseMapping:
    @pytest.mark.parametrize("phase", list(Phase))
    def test_agent_understands_every_persisted_session_phase(
        self, phase: Phase
    ) -> None:
        assert AgentPhase(phase).value == phase.value


class TestSendMessageConsumesCurationEvents:
    def test_send_message_consumes_user_curation_events_after_runner(self) -> None:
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
        repository = _SessionRepositoryStub(session=session)
        service = Conversation(
            session_repository=repository,
            runner=_EmptyRunner(),
            active_runs=ActiveRuns(),
            message_attachment_store=_MessageAttachmentStoreStub(),
            title_generator=_TitleGeneratorStub(),
        )

        async def run() -> None:
            async for _ in service.send_message(
                session_id=session.id,
                user_id=user_id,
                content="weiter",
            ):
                pass

        asyncio.run(run())

        assert event.consumed is True

    def test_send_message_does_not_consume_user_curation_events_when_cancelled(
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
        repository = _SessionRepositoryStub(session=session)
        service = Conversation(
            session_repository=repository,
            runner=_CancelledRunner(),
            active_runs=ActiveRuns(),
            message_attachment_store=_MessageAttachmentStoreStub(),
            title_generator=_TitleGeneratorStub(),
        )

        async def run() -> None:
            async for _ in service.send_message(
                session_id=session.id,
                user_id=user_id,
                content="weiter",
            ):
                pass

        asyncio.run(run())

        assert event.consumed is False


class _MemoryCheckpointStore(SqlAgentCheckpointStore):
    def __init__(self) -> None:
        self.checkpoint: AgentCheckpoint | None = None

    async def load(self, *, session_id: UUID) -> AgentCheckpoint | None:
        return self.checkpoint

    async def save(self, *, session_id: UUID, commit: AgentCommit) -> None:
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


def _runner(llm: FunctionModel, checkpoints: SqlAgentCheckpointStore) -> AgentRunner:
    model = LLMModelInfo(
        id="scripted",
        provider_model="scripted",
        presentation=ModelPresentation(label="Scripted", profile="test", order=0),
    )
    return AgentRunner(
        llm=llm,
        chat_models=cast(ChatModels, None),
        spotify=cast(SpotifyClient, SimpleNamespace(http=_SpotifyHttp())),
        input_builder=BuildAgentInput(_MessageAttachmentStoreStub()),
        checkpoints=checkpoints,
        llm_registry=LLMRegistry(
            LLMConfig(version=1, default_model_id="scripted", models=(model,))
        ),
    )


def _endless_model() -> FunctionModel:
    async def stream(
        _messages: list[ModelMessage], _info: AgentInfo
    ) -> AsyncIterator[str]:
        yield "Moment"
        await asyncio.Event().wait()

    return FunctionModel(stream_function=stream, model_name="scripted")


async def _run(runner: AgentRunner, session: Session) -> list[object]:
    run = ActiveRun(session.id)
    return [event async for event in runner.run(session=session, run=run)]


class TestAgentRunner:
    def test_next_run_continues_from_the_saved_checkpoint(self) -> None:
        checkpoints = _MemoryCheckpointStore()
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

    def test_stop_does_not_wait_for_a_pending_pause(self) -> None:
        # The pause waits for a step that never ends; the stop still lands.
        events = asyncio.run(_send_after_first_chunk(RunCommand.PAUSE, RunCommand.STOP))

        assert events[-1] == RunnerCancelled()


async def _send_after_first_chunk(*commands: RunCommand) -> list[RunnerEvent]:
    session = Session.create(title="Deck", owner_id=UUID(int=21))
    session.add_user_message("Hallo")
    runner = _runner(_endless_model(), _MemoryCheckpointStore())
    run = ActiveRun(session.id)
    events: list[RunnerEvent] = []
    async with asyncio.timeout(5):
        async for event in runner.run(session=session, run=run):
            events.append(event)
            if isinstance(event, RunnerAssistantMessageChunk):
                for command in commands:
                    run.send(command)
    return events
