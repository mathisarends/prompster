import asyncio
from collections.abc import AsyncIterator
from contextlib import aclosing
from datetime import UTC, datetime
from uuid import UUID

import pytest
from dishka import Provider, Scope, make_async_container, provide
from doubles.runs import InMemoryRunInbox, InMemoryRunQueue
from doubles.scopes import scoped
from doubles.sessions import (
    FakeMessageAttachmentStore,
    FakeSessionRepository,
    FakeSessionSummaryQuery,
)
from fastapi_canon import Scoped
from structlog.processors import format_exc_info
from structlog.testing import capture_logs

from backend.features.session.application import (
    ActiveRun,
    AssistantMessageCancelled,
    AssistantMessageCompleted,
    AssistantMessageStarted,
    Event,
    ImageUpload,
    InvalidImageAttachmentError,
    OnboardingQuestionAsked,
    PlaylistSet,
    PlaylistTrackAdded,
    PlaylistTrackRemoved,
    PlaylistTrackReplaced,
    ResolveImageUrls,
    Run,
    RunCommand,
    RunInProgressError,
    RunKind,
    Runner,
    RunnerAssistantMessage,
    RunnerAssistantMessageChunk,
    RunnerCancelled,
    RunnerEvent,
    RunnerPlaylistTrackReplacement,
    RunnerPlaylistTracksAdded,
    RunnerPlaylistTracksRemoved,
    RunnerPlaylistTracksReplaced,
    RunnerPlaylistUpdated,
    RunnerQuestionAsked,
    RunnerSuspendedForInput,
    RunnerToolCallCompleted,
    RunnerToolCallRetry,
    RunnerToolCallStarted,
    Sessions,
    Snapshot,
    StashImage,
    Summary,
    SuspendedForInput,
    TitleGenerated,
    TitleGenerator,
    ToolCallResolved,
    ToolCallRetry,
    ToolCallSequenceAdded,
    Turn,
)
from backend.features.session.application.conversation import (
    Conversation,
    ImageReference,
)
from backend.features.session.domain import (
    DECIDE_FOR_ME_OPTION,
    AssistantMessage,
    CompletedCall,
    ImageAttachment,
    InvalidPhaseTransitionError,
    PendingCall,
    Phase,
    Playlist,
    PlaylistTrack,
    Session,
    SessionAccessDeniedError,
    SessionRepository,
    ToolCallSequence,
    ToolFunction,
    UserMessage,
)

_TEST_TIME = datetime(2024, 1, 1, tzinfo=UTC)


class _SessionTitleGeneratorStub(TitleGenerator):
    def __init__(
        self,
        generated_title: str = "",
        *,
        error: Exception | None = None,
    ) -> None:
        self._generated_title = generated_title
        self._error = error
        self.received_initial_prompt: str | None = None
        self.call_count = 0

    async def generate(self, initial_prompt: str) -> str:
        self.received_initial_prompt = initial_prompt
        self.call_count += 1
        if self._error is not None:
            raise self._error
        return self._generated_title


class _SessionRunnerStub(Runner):
    def __init__(
        self,
        chunks: list[str] | None = None,
        events: list[RunnerEvent] | None = None,
    ) -> None:
        self._chunks = chunks or ["Hello", " world"]
        self._events = events
        self.ran_sessions: list[Session] = []
        self.ran_model_ids: list[str | None] = []

    async def run(
        self,
        *,
        session: Session,
        run: ActiveRun,
        model_id: str | None = None,
    ) -> AsyncIterator[RunnerEvent]:
        self.ran_sessions.append(session)
        self.ran_model_ids.append(model_id)
        if self._events is not None:
            for event in self._events:
                yield event
            return

        for chunk in self._chunks:
            yield RunnerAssistantMessageChunk(chunk=chunk)
        yield RunnerAssistantMessage(content="".join(self._chunks))


class _RunnerCancelledByFirstCommand(Runner):
    def __init__(self) -> None:
        self.received_commands: list[RunCommand] = []

    async def run(
        self,
        *,
        session: Session,
        run: ActiveRun,
        model_id: str | None = None,
    ) -> AsyncIterator[RunnerEvent]:
        yield RunnerAssistantMessageChunk(chunk="Moment")
        async for command in run.commands():
            self.received_commands.append(command)
            break
        yield RunnerCancelled()


class _ObservedSessions(Provider):
    def __init__(self, repository: SessionRepository) -> None:
        super().__init__()
        self._repository = repository
        self.is_open = False

    @provide(scope=Scope.REQUEST)
    async def open(self) -> AsyncIterator[SessionRepository]:
        self.is_open = True
        yield self._repository
        self.is_open = False


class _ScopeObservingRunner(Runner):
    def __init__(self, sessions: _ObservedSessions) -> None:
        self._sessions = sessions
        self.saw_open_scope: bool | None = None

    async def run(
        self,
        *,
        session: Session,
        run: ActiveRun,
        model_id: str | None = None,
    ) -> AsyncIterator[RunnerEvent]:
        self.saw_open_scope = self._sessions.is_open
        yield RunnerAssistantMessage(content="Fertig")


class _FailingRunner(Runner):
    async def run(
        self,
        *,
        session: Session,
        run: ActiveRun,
        model_id: str | None = None,
    ) -> AsyncIterator[RunnerEvent]:
        yield RunnerAssistantMessageChunk(chunk="Moment")
        raise ConnectionError("model unavailable")


def _make_management_service(
    *,
    repository: FakeSessionRepository | None = None,
    summary_query: FakeSessionSummaryQuery | None = None,
    message_attachment_store: FakeMessageAttachmentStore | None = None,
) -> Sessions:
    return Sessions(
        session_repository=repository or FakeSessionRepository(),
        session_summary_query=summary_query or FakeSessionSummaryQuery(summaries=[]),
        message_attachment_store=message_attachment_store
        or FakeMessageAttachmentStore(),
    )


class _QueuedAndRunTurns:
    def __init__(
        self, conversation: Conversation, turn: Turn, queue: InMemoryRunQueue
    ) -> None:
        self._conversation = conversation
        self._turn = turn
        self._queue = queue

    async def send_message(self, **message) -> AsyncIterator[Event]:
        run = await self._conversation.send_message(**message)
        async for event in self._events_of(run):
            yield event

    async def complete_onboarding(self, **onboarding) -> AsyncIterator[Event]:
        run = await self._conversation.complete_onboarding(**onboarding)
        async for event in self._events_of(run):
            yield event

    async def submit_onboarding_answer(self, **answer) -> Session:
        return await self._conversation.submit_onboarding_answer(**answer)

    async def control_run(self, **control) -> bool:
        return await self._conversation.control_run(**control)

    async def _events_of(self, run: Run) -> AsyncIterator[Event]:
        claimed = await self._queue.claim(lease_seconds=60)
        assert claimed == run
        try:
            async with aclosing(self._turn.events(run)) as events:
                async for event in events:
                    yield event
        finally:
            await self._queue.remove(run.id)


def _make_conversation_service(
    *,
    repository: FakeSessionRepository | None = None,
    sessions: Scoped[SessionRepository] | None = None,
    runner: Runner | None = None,
    queue: InMemoryRunQueue | None = None,
    message_attachment_store: FakeMessageAttachmentStore | None = None,
    title_generator: _SessionTitleGeneratorStub | None = None,
) -> _QueuedAndRunTurns:
    stored = repository or FakeSessionRepository()
    runs = queue or InMemoryRunQueue()
    inbox = InMemoryRunInbox()
    conversation = Conversation(
        sessions=stored,
        runs=runs,
        inbox=inbox,
        message_attachment_store=message_attachment_store
        or FakeMessageAttachmentStore(),
    )
    turn = Turn(
        sessions=sessions or scoped(SessionRepository, stored),
        runner=runner or _SessionRunnerStub(),
        inbox=inbox,
        title_generator=title_generator or _SessionTitleGeneratorStub(),
    )
    return _QueuedAndRunTurns(conversation, turn, runs)


def _queue_with_a_turn_of(session: Session) -> InMemoryRunQueue:
    return InMemoryRunQueue(
        Run(id=UUID(int=900), session_id=session.id, kind=RunKind.MESSAGE)
    )


async def _collect_events(iterator):
    return [event async for event in iterator]


class TestSessionsGetById:
    def test_loads_session_and_allows_owner(self) -> None:
        owner_id = UUID(int=1)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        repository = FakeSessionRepository(session)
        service = _make_management_service(repository=repository)

        result = asyncio.run(service.get_by_id(session_id=session.id, user_id=owner_id))

        assert result is session

    def test_raises_when_user_does_not_own_session(self) -> None:
        session = Session.create(title="Roadtrip", owner_id=UUID(int=2))
        repository = FakeSessionRepository(session)
        service = _make_management_service(repository=repository)

        with pytest.raises(SessionAccessDeniedError, match="does not have access"):
            asyncio.run(service.get_by_id(session_id=session.id, user_id=UUID(int=3)))


class TestSessionsCreate:
    def test_creates_session_with_pending_empty_title(self) -> None:
        owner_id = UUID(int=4)
        repository = FakeSessionRepository()
        service = _make_management_service(repository=repository)

        created = asyncio.run(service.create(owner_id=owner_id))

        assert repository.saved_sessions == [created]
        assert created.title == ""
        assert created.owner_id == owner_id
        assert len(created.entries) == 0
        assert created.phase == Phase.ONBOARDING


class TestSessionsUpdate:
    def test_renames_session_and_returns_it(self) -> None:
        owner_id = UUID(int=5)
        session = Session.create(title="Old", owner_id=owner_id)
        repository = FakeSessionRepository(session)
        service = _make_management_service(repository=repository)

        result = asyncio.run(
            service.update(session_id=session.id, user_id=owner_id, title="New")
        )

        assert result.id == session.id
        assert result.title == "New"
        assert repository.saved_sessions == [session]

    def test_raises_when_user_does_not_own_session(self) -> None:
        session = Session.create(title="Old", owner_id=UUID(int=6))
        repository = FakeSessionRepository(session)
        service = _make_management_service(repository=repository)

        with pytest.raises(SessionAccessDeniedError, match="does not have access"):
            asyncio.run(
                service.update(session_id=session.id, user_id=UUID(int=7), title="New")
            )


class TestSessionsDelete:
    def test_deletes_session_by_id(self) -> None:
        owner_id = UUID(int=8)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        repository = FakeSessionRepository(session)
        attachment_store = FakeMessageAttachmentStore()
        service = _make_management_service(
            repository=repository,
            message_attachment_store=attachment_store,
        )

        asyncio.run(service.delete(session_id=session.id, user_id=owner_id))

        assert session.id not in repository.sessions
        assert attachment_store.deleted_sessions == [(owner_id, session.id)]

    def test_raises_when_user_does_not_own_session(self) -> None:
        session = Session.create(title="Roadtrip", owner_id=UUID(int=9))
        repository = FakeSessionRepository(session)
        service = _make_management_service(repository=repository)

        with pytest.raises(SessionAccessDeniedError, match="does not have access"):
            asyncio.run(service.delete(session_id=session.id, user_id=UUID(int=10)))


class TestSessionsStar:
    def test_marks_session_as_starred_and_persists(self) -> None:
        owner_id = UUID(int=11)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        repository = FakeSessionRepository(session)
        service = _make_management_service(repository=repository)

        result = asyncio.run(service.star(session_id=session.id, user_id=owner_id))

        assert result is session
        assert result.is_starred is True
        assert repository.saved_sessions == [session]

    def test_raises_when_user_does_not_own_session(self) -> None:
        session = Session.create(title="Roadtrip", owner_id=UUID(int=12))
        repository = FakeSessionRepository(session)
        service = _make_management_service(repository=repository)

        with pytest.raises(SessionAccessDeniedError, match="does not have access"):
            asyncio.run(service.star(session_id=session.id, user_id=UUID(int=13)))


class TestSessionsUnstar:
    def test_marks_session_as_not_starred_and_persists(self) -> None:
        owner_id = UUID(int=14)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        session.star()
        repository = FakeSessionRepository(session)
        service = _make_management_service(repository=repository)

        result = asyncio.run(service.unstar(session_id=session.id, user_id=owner_id))

        assert result is session
        assert result.is_starred is False
        assert repository.saved_sessions == [session]

    def test_raises_when_user_does_not_own_session(self) -> None:
        session = Session.create(title="Roadtrip", owner_id=UUID(int=15))
        repository = FakeSessionRepository(session)
        service = _make_management_service(repository=repository)

        with pytest.raises(SessionAccessDeniedError, match="does not have access"):
            asyncio.run(service.unstar(session_id=session.id, user_id=UUID(int=16)))


class TestSessionsList:
    def test_delegates_to_session_summary_query(self) -> None:
        owner_id = UUID(int=17)
        summaries = [
            Summary(
                id=UUID(int=18),
                title="Roadtrip",
                is_starred=False,
                created_at=datetime(2026, 1, 1, tzinfo=UTC),
                last_activity_at=datetime(2026, 1, 2, tzinfo=UTC),
            )
        ]
        query = FakeSessionSummaryQuery(summaries=summaries)
        service = _make_management_service(summary_query=query)

        result = asyncio.run(service.list(owner_id=owner_id, limit=10, offset=20))

        assert result == summaries
        assert query.received_owner_id == owner_id
        assert query.received_limit == 10
        assert query.received_offset == 20

    def test_searches_when_a_non_empty_query_is_provided(self) -> None:
        owner_id = UUID(int=19)
        query = FakeSessionSummaryQuery(summaries=[])
        service = _make_management_service(summary_query=query)

        asyncio.run(
            service.list(
                owner_id=owner_id,
                query="  techno  ",
                limit=10,
                offset=20,
            )
        )

        assert query.received_owner_id == owner_id
        assert query.received_query == "techno"
        assert query.received_limit == 10
        assert query.received_offset == 20


class TestSessionImageUrlResolver:
    def test_resolves_each_referenced_image_once(self) -> None:
        owner_id = UUID(int=20)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        storage_key = f"users/{owner_id}/chat/{session.id}/image.png"
        image = ImageAttachment.create(
            storage_key=storage_key,
            content_type="image/png",
            file_name="image.png",
            size_bytes=123,
        )
        session.add_user_message("first image", image_attachments=[image])
        session.add_user_message("same image", image_attachments=[image])
        attachment_store = FakeMessageAttachmentStore()
        resolver = ResolveImageUrls(attachment_store)

        urls = asyncio.run(resolver(session=session))

        assert urls == {storage_key: f"https://example.com/{storage_key}"}
        assert attachment_store.signed_url_requests == [(storage_key, 86_400)]


class TestSessionsSearch:
    def test_delegates_to_session_summary_query(self) -> None:
        owner_id = UUID(int=21)
        summaries = [
            Summary(
                id=UUID(int=22),
                title="Techno Mix",
                is_starred=True,
                created_at=datetime(2026, 1, 1, tzinfo=UTC),
                last_activity_at=datetime(2026, 1, 2, tzinfo=UTC),
            )
        ]
        query = FakeSessionSummaryQuery(summaries=summaries)
        service = _make_management_service(summary_query=query)

        result = asyncio.run(
            service.search(owner_id=owner_id, query="techno", limit=5, offset=15)
        )

        assert result == summaries
        assert query.received_owner_id == owner_id
        assert query.received_query == "techno"
        assert query.received_limit == 5
        assert query.received_offset == 15


class TestSessionsSendMessage:
    def test_persists_user_message_and_streams_llm(self) -> None:
        owner_id = UUID(int=23)
        prompt = "spiele rihanna hits"
        session = Session.create(title="Rihanna Deck", owner_id=owner_id)
        repository = FakeSessionRepository(session)
        runner = _SessionRunnerStub(chunks=["Hi"])
        service = _make_conversation_service(
            repository=repository,
            runner=runner,
        )

        events = asyncio.run(
            _collect_events(
                service.send_message(
                    session_id=session.id,
                    user_id=owner_id,
                    content=prompt,
                )
            )
        )

        user_messages = [
            entry for entry in session.entries if isinstance(entry, UserMessage)
        ]
        assert len(user_messages) == 1
        assert user_messages[0].content == prompt
        assert any(isinstance(event, AssistantMessageStarted) for event in events)
        assert isinstance(events[-1], AssistantMessageCompleted)

    def test_forwards_model_id_to_runner_on_send_message(self) -> None:
        owner_id = UUID(int=24)
        session = Session.create(title="Rihanna Deck", owner_id=owner_id)
        repository = FakeSessionRepository(session)
        runner = _SessionRunnerStub(chunks=["Hi"])
        service = _make_conversation_service(repository=repository, runner=runner)

        asyncio.run(
            _collect_events(
                service.send_message(
                    session_id=session.id,
                    user_id=owner_id,
                    content="spiele rihanna hits",
                    model_id="gpt-6-terra-US",
                )
            )
        )

        assert runner.ran_model_ids == ["gpt-6-terra-US"]

    def test_stashes_image_attachment(self) -> None:
        owner_id = UUID(int=25)
        attachment_store = FakeMessageAttachmentStore()
        service = StashImage(
            message_attachment_store=attachment_store,
        )

        uploaded = asyncio.run(
            service(
                user_id=owner_id,
                image=ImageUpload(
                    file_name="shot.png",
                    content_type="image/png",
                    content=b"1234",
                ),
            )
        )

        assert uploaded.storage_key.startswith(f"users/{owner_id}/stash/")
        assert uploaded.content_type == "image/png"
        assert attachment_store.existing_storage_keys == {uploaded.storage_key}

    def test_promotes_stashed_image_attachments_on_send_message(self) -> None:
        owner_id = UUID(int=26)
        session = Session.create(title="Rihanna Deck", owner_id=owner_id)
        repository = FakeSessionRepository(session)
        attachment_store = FakeMessageAttachmentStore()
        service = _make_conversation_service(
            repository=repository,
            message_attachment_store=attachment_store,
        )
        attachment_id = UUID(int=27)
        storage_key = f"users/{owner_id}/stash/{attachment_id}.png"
        attachment_store.existing_storage_keys.add(storage_key)

        asyncio.run(
            _collect_events(
                service.send_message(
                    session_id=session.id,
                    user_id=owner_id,
                    content="analysiere den screenshot",
                    image_attachments=[
                        ImageReference(
                            id=attachment_id,
                            storage_key=storage_key,
                            file_name="shot.png",
                            content_type="image/png",
                            size_bytes=4,
                        )
                    ],
                )
            )
        )

        message = next(
            entry for entry in session.entries if isinstance(entry, UserMessage)
        )
        expected_key = f"users/{owner_id}/chat/{session.id}/{attachment_id}.png"
        assert len(message.image_attachments) == 1
        assert message.image_attachments[0].content_type == "image/png"
        assert message.image_attachments[0].storage_key == expected_key
        assert attachment_store.promoted_calls == [(owner_id, session.id, storage_key)]

    def test_rejects_invalid_image_content_type(self) -> None:
        owner_id = UUID(int=28)
        session = Session.create(title="Rihanna Deck", owner_id=owner_id)
        attachment_id = UUID(int=29)
        service = _make_conversation_service(
            repository=FakeSessionRepository(session),
        )

        with pytest.raises(
            InvalidImageAttachmentError, match="Unsupported image content type"
        ):
            asyncio.run(
                _collect_events(
                    service.send_message(
                        session_id=session.id,
                        user_id=owner_id,
                        content="analysiere den screenshot",
                        image_attachments=[
                            ImageReference(
                                id=attachment_id,
                                storage_key=(
                                    f"users/{owner_id}/stash/{attachment_id}.gif"
                                ),
                                file_name="shot.gif",
                                content_type="image/gif",
                                size_bytes=4,
                            )
                        ],
                    )
                )
            )

    def test_generates_title_for_untitled_session_during_message_stream(self) -> None:
        owner_id = UUID(int=30)
        prompt = "spiele was ruhiges"
        session = Session.create(title="", owner_id=owner_id)
        repository = FakeSessionRepository(session)
        generator = _SessionTitleGeneratorStub(generated_title=f"  {'A' * 130}  ")
        service = _make_conversation_service(
            repository=repository,
            title_generator=generator,
        )

        events = asyncio.run(
            _collect_events(
                service.send_message(
                    session_id=session.id,
                    user_id=owner_id,
                    content=prompt,
                )
            )
        )

        title_events = [event for event in events if isinstance(event, TitleGenerated)]
        assert title_events == [TitleGenerated(title="A" * 120)]
        assert session.title == "A" * 120
        assert generator.received_initial_prompt == prompt
        assert generator.call_count == 1
        assert any(isinstance(event, AssistantMessageCompleted) for event in events)

    def test_does_not_generate_title_for_already_titled_session(self) -> None:
        owner_id = UUID(int=31)
        session = Session.create(title="Rihanna Deck", owner_id=owner_id)
        generator = _SessionTitleGeneratorStub(generated_title="New Title")
        service = _make_conversation_service(
            repository=FakeSessionRepository(session),
            title_generator=generator,
        )

        events = asyncio.run(
            _collect_events(
                service.send_message(
                    session_id=session.id,
                    user_id=owner_id,
                    content="spiele rihanna hits",
                )
            )
        )

        assert not any(isinstance(event, TitleGenerated) for event in events)
        assert session.title == "Rihanna Deck"
        assert generator.call_count == 0

    def test_title_generator_error_falls_back_without_breaking_stream(self) -> None:
        owner_id = UUID(int=32)
        session = Session.create(title="", owner_id=owner_id)
        generator = _SessionTitleGeneratorStub(error=RuntimeError("title failed"))
        service = _make_conversation_service(
            repository=FakeSessionRepository(session),
            title_generator=generator,
        )

        with capture_logs(processors=[format_exc_info]) as logs:
            events = asyncio.run(
                _collect_events(
                    service.send_message(
                        session_id=session.id,
                        user_id=owner_id,
                        content="spiele rihanna hits",
                    )
                )
            )

        assert TitleGenerated(title="New Session") in events
        assert session.title == "New Session"
        [failure] = [log for log in logs if log["log_level"] == "error"]
        assert failure["event"] == "session.title_generation_failed"
        assert "RuntimeError: title failed" in failure["exception"]
        assert any(isinstance(event, AssistantMessageCompleted) for event in events)

    def test_batches_consecutive_tool_calls_into_one_sequence(self) -> None:
        owner_id = UUID(int=33)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        first_call = PendingCall(
            id="call-1",
            function=ToolFunction(name="search_tracks", arguments={"query": "70s"}),
        )
        second_call = PendingCall(
            id="call-2",
            function=ToolFunction(name="search_tracks", arguments={"query": "80s"}),
        )
        runner = _SessionRunnerStub(
            events=[
                RunnerToolCallStarted(call=first_call),
                RunnerToolCallCompleted(
                    tool_call_id="call-1",
                    result="result-1",
                ),
                RunnerToolCallStarted(call=second_call),
                RunnerToolCallCompleted(
                    tool_call_id="call-2",
                    result="result-2",
                ),
            ]
        )
        repository = FakeSessionRepository(session)
        service = _make_conversation_service(repository=repository, runner=runner)

        events = asyncio.run(
            _collect_events(
                service.send_message(
                    session_id=session.id,
                    user_id=owner_id,
                    content="baue ein decades deck",
                )
            )
        )

        sequences = [
            entry for entry in session.entries if isinstance(entry, ToolCallSequence)
        ]
        assert len(sequences) == 1
        assert [call.id for call in sequences[0].calls] == ["call-1", "call-2"]
        assert all(isinstance(call, CompletedCall) for call in sequences[0].calls)
        sequence_added_events = [
            event for event in events if isinstance(event, ToolCallSequenceAdded)
        ]
        assert len(sequence_added_events) == 2
        assert {event.sequence.id for event in sequence_added_events} == {
            sequences[0].id
        }
        resolved_events = [
            event for event in events if isinstance(event, ToolCallResolved)
        ]
        assert [event.sequence_id for event in resolved_events] == [
            sequences[0].id,
            sequences[0].id,
        ]

    def test_emits_playlist_set_for_initial_runner_playlist(self) -> None:
        owner_id = UUID(int=34)
        playlist_id = UUID(int=35)
        track = PlaylistTrack.create(title="Take On Me", artist="a-ha", year=1985)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        runner = _SessionRunnerStub(
            events=[
                RunnerPlaylistUpdated(
                    playlist=Playlist.restore(
                        id=playlist_id,
                        name="80er Party",
                        tracks=[track],
                        created_at=_TEST_TIME,
                    )
                )
            ]
        )
        repository = FakeSessionRepository(session)
        service = _make_conversation_service(repository=repository, runner=runner)

        events = asyncio.run(
            _collect_events(
                service.send_message(
                    session_id=session.id,
                    user_id=owner_id,
                    content="baue ein 80er deck",
                )
            )
        )

        playlist_event = next(
            event for event in events if isinstance(event, PlaylistSet)
        )
        assert playlist_event.playlist.id == playlist_id
        assert playlist_event.playlist.name == "80er Party"
        assert playlist_event.playlist.tracks == [track]
        assert session.playlist is not None
        assert session.playlist.id == playlist_id

    def test_emits_playlist_set_for_initial_runner_track_addition(self) -> None:
        owner_id = UUID(int=36)
        playlist_id = UUID(int=37)
        track = PlaylistTrack.create(title="Take On Me", artist="a-ha", year=1985)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        runner = _SessionRunnerStub(
            events=[
                RunnerPlaylistTracksAdded(
                    playlist_id=playlist_id,
                    tracks=[track],
                )
            ]
        )
        repository = FakeSessionRepository(session)
        service = _make_conversation_service(repository=repository, runner=runner)

        events = asyncio.run(
            _collect_events(
                service.send_message(
                    session_id=session.id,
                    user_id=owner_id,
                    content="leg den song ins deck",
                )
            )
        )

        playlist_event = next(
            event for event in events if isinstance(event, PlaylistSet)
        )
        assert playlist_event.playlist.id == playlist_id
        assert playlist_event.playlist.tracks == [track]
        assert not any(isinstance(event, PlaylistTrackAdded) for event in events)
        assert session.playlist is not None
        assert session.playlist.id == playlist_id

    def test_emits_playlist_track_diffs_for_runner_playlist_mutations(self) -> None:
        owner_id = UUID(int=38)
        playlist_id = UUID(int=39)
        removed_track = PlaylistTrack.create(
            title="Take On Me",
            artist="a-ha",
            year=1985,
        )
        added_track = PlaylistTrack.create(
            title="Billie Jean",
            artist="Michael Jackson",
            year=1982,
        )
        replacement_track = PlaylistTrack.create(
            title="Africa",
            artist="Toto",
            year=1982,
        )
        session = Session.restore(
            id=UUID(int=40),
            created_at=_TEST_TIME,
            title="Roadtrip",
            entries=[],
            owner_id=owner_id,
            playlist=Playlist.restore(
                id=playlist_id, tracks=[removed_track], created_at=_TEST_TIME
            ),
        )
        runner = _SessionRunnerStub(
            events=[
                RunnerPlaylistTracksAdded(
                    playlist_id=playlist_id,
                    tracks=[added_track],
                ),
                RunnerPlaylistTracksReplaced(
                    playlist_id=playlist_id,
                    replacements=[
                        RunnerPlaylistTrackReplacement(
                            track_id=added_track.id,
                            track=replacement_track,
                        )
                    ],
                ),
                RunnerPlaylistTracksRemoved(
                    playlist_id=playlist_id,
                    track_ids=[removed_track.id],
                ),
            ]
        )
        repository = FakeSessionRepository(session)
        service = _make_conversation_service(repository=repository, runner=runner)

        events = asyncio.run(
            _collect_events(
                service.send_message(
                    session_id=session.id,
                    user_id=owner_id,
                    content="aendere die playlist",
                )
            )
        )

        assert any(
            isinstance(event, PlaylistTrackAdded) and event.track is added_track
            for event in events
        )
        assert any(
            isinstance(event, PlaylistTrackReplaced)
            and event.track_id == added_track.id
            and event.track is replacement_track
            for event in events
        )
        assert any(
            isinstance(event, PlaylistTrackRemoved)
            and event.track_id == removed_track.id
            for event in events
        )
        assert session.playlist is not None
        assert session.playlist.tracks == [replacement_track]

    def test_persists_partial_assistant_message_when_runner_is_cancelled(self) -> None:
        owner_id = UUID(int=41)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        repository = FakeSessionRepository(session)
        runner = _SessionRunnerStub(
            events=[
                RunnerAssistantMessageChunk(chunk="Hi"),
                RunnerCancelled(),
            ]
        )
        service = _make_conversation_service(repository=repository, runner=runner)

        events = asyncio.run(
            _collect_events(
                service.send_message(
                    session_id=session.id,
                    user_id=owner_id,
                    content="weiter",
                )
            )
        )

        assert any(isinstance(event, AssistantMessageCancelled) for event in events)
        assistant_messages = [
            entry for entry in session.entries if isinstance(entry, AssistantMessage)
        ]
        assert len(assistant_messages) == 1
        assert assistant_messages[0].content == "Hi"
        assert repository.saved_sessions == [session, session]

    def test_streams_the_retry_of_a_pending_tool_call(self) -> None:
        owner_id = UUID(int=42)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        repository = FakeSessionRepository(session)
        search = ToolFunction(name="search_tracks", arguments={"query": "ski"})
        runner = _SessionRunnerStub(
            events=[
                RunnerToolCallStarted(call=PendingCall(id="call-1", function=search)),
                RunnerToolCallRetry(
                    tool_call_id="call-1",
                    name="search_tracks",
                    attempt=1,
                    max_attempts=3,
                ),
                RunnerToolCallCompleted(tool_call_id="call-1", result="ok"),
            ]
        )
        service = _make_conversation_service(repository=repository, runner=runner)

        events = asyncio.run(
            _collect_events(
                service.send_message(
                    session_id=session.id, user_id=owner_id, content="weiter"
                )
            )
        )

        started, retried = events[:2]
        assert isinstance(started, ToolCallSequenceAdded)
        assert isinstance(retried, ToolCallRetry)
        assert retried.sequence_id == started.sequence.id

    def test_removes_parallel_pending_tool_calls_when_runner_is_cancelled(
        self,
    ) -> None:
        owner_id = UUID(int=42)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        search = ToolFunction(name="search_tracks", arguments={"query": "ski"})
        repository = FakeSessionRepository(session)
        runner = _SessionRunnerStub(
            events=[
                RunnerToolCallStarted(call=PendingCall(id="call-1", function=search)),
                RunnerToolCallStarted(call=PendingCall(id="call-2", function=search)),
                RunnerCancelled(),
            ]
        )
        service = _make_conversation_service(repository=repository, runner=runner)

        asyncio.run(
            _collect_events(
                service.send_message(
                    session_id=session.id,
                    user_id=owner_id,
                    content="weiter",
                )
            )
        )

        assert [
            entry for entry in session.entries if isinstance(entry, ToolCallSequence)
        ] == []
        assert repository.saved_sessions == [session, session]

    def test_turn_keeps_no_session_scope_open_while_the_runner_works(self) -> None:
        owner_id = UUID(int=42)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        repository = FakeSessionRepository(session)
        observed = _ObservedSessions(repository)
        sessions = Scoped(make_async_container(observed), SessionRepository)
        runner = _ScopeObservingRunner(observed)
        service = _make_conversation_service(
            repository=repository, sessions=sessions, runner=runner
        )

        asyncio.run(
            _collect_events(
                service.send_message(
                    session_id=session.id, user_id=owner_id, content="los"
                )
            )
        )

        assert runner.saw_open_scope is False
        assert repository.saved_sessions == [session, session]

    def test_failed_turn_keeps_the_queued_message_only(self) -> None:
        owner_id = UUID(int=42)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        repository = FakeSessionRepository(session)
        service = _make_conversation_service(
            repository=repository, runner=_FailingRunner()
        )

        with pytest.raises(ConnectionError):
            asyncio.run(
                _collect_events(
                    service.send_message(
                        session_id=session.id, user_id=owner_id, content="los"
                    )
                )
            )

        assert repository.saved_sessions == [session]

    def test_control_run_hands_the_command_to_the_running_turn(self) -> None:
        owner_id = UUID(int=43)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        repository = FakeSessionRepository(session)
        runner = _RunnerCancelledByFirstCommand()
        service = _make_conversation_service(repository=repository, runner=runner)

        async def stop_while_streaming() -> bool:
            events = service.send_message(
                session_id=session.id, user_id=owner_id, content="los"
            )
            await anext(events)
            delivered = await service.control_run(
                session_id=session.id, user_id=owner_id, command=RunCommand.STOP
            )
            async for _ in events:
                pass
            return delivered

        delivered = asyncio.run(stop_while_streaming())

        assert delivered is True
        assert runner.received_commands == [RunCommand.STOP]

    def test_control_run_without_a_running_turn_does_nothing(self) -> None:
        owner_id = UUID(int=43)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        repository = FakeSessionRepository(session)
        service = _make_conversation_service(repository=repository)

        delivered = asyncio.run(
            service.control_run(
                session_id=session.id, user_id=owner_id, command=RunCommand.PAUSE
            )
        )

        assert delivered is False

    def test_control_run_rejects_other_users(self) -> None:
        session = Session.create(title="Roadtrip", owner_id=UUID(int=43))
        repository = FakeSessionRepository(session)
        service = _make_conversation_service(
            repository=repository, queue=_queue_with_a_turn_of(session)
        )

        with pytest.raises(SessionAccessDeniedError):
            asyncio.run(
                service.control_run(
                    session_id=session.id,
                    user_id=UUID(int=99),
                    command=RunCommand.STOP,
                )
            )

    def test_send_message_rejects_other_users_without_claiming_the_run(self) -> None:
        session = Session.create(title="Roadtrip", owner_id=UUID(int=43))
        service = _make_conversation_service(
            repository=FakeSessionRepository(session),
            queue=_queue_with_a_turn_of(session),
        )

        with pytest.raises(SessionAccessDeniedError):
            asyncio.run(
                _collect_events(
                    service.send_message(
                        session_id=session.id, user_id=UUID(int=99), content="los"
                    )
                )
            )

    def test_send_message_refuses_a_second_turn_before_storing_anything(
        self,
    ) -> None:
        owner_id = UUID(int=45)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        repository = FakeSessionRepository(session)
        service = _make_conversation_service(
            repository=repository, queue=_queue_with_a_turn_of(session)
        )

        with pytest.raises(RunInProgressError):
            asyncio.run(
                _collect_events(
                    service.send_message(
                        session_id=session.id, user_id=owner_id, content="nochmal"
                    )
                )
            )
        assert repository.saved_sessions == []
        assert session.entries == ()

    def test_send_message_releases_the_session_when_the_turn_ends(self) -> None:
        owner_id = UUID(int=46)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        repository = FakeSessionRepository(session)
        runner = _SessionRunnerStub()
        service = _make_conversation_service(repository=repository, runner=runner)

        async def send_twice() -> None:
            for content in ("eins", "zwei"):
                await _collect_events(
                    service.send_message(
                        session_id=session.id, user_id=owner_id, content=content
                    )
                )

        asyncio.run(send_twice())

        assert len(runner.ran_sessions) == 2

    def test_submit_onboarding_answer_persists_single_answer(self) -> None:
        owner_id = UUID(int=44)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        question = session.add_onboarding_question(
            question_text="Fuer wen ist die Playlist?",
            options=("Freunde", "Familie"),
        )
        runner = _SessionRunnerStub(
            events=[
                RunnerSuspendedForInput(
                    question="Welche Dekade?",
                    options=["80er", "90er"],
                )
            ]
        )
        repository = FakeSessionRepository(session)
        service = _make_conversation_service(repository=repository, runner=runner)

        saved_session = asyncio.run(
            service.submit_onboarding_answer(
                session_id=session.id,
                user_id=owner_id,
                question_id=question.id,
                answer="Freunde",
            )
        )

        assert question.is_answered is True
        assert question.answer == "Freunde"
        assert saved_session is session
        assert repository.saved_sessions == [session]
        assert runner.ran_sessions == []

    def test_persists_intermediate_onboarding_question_without_suspending(self) -> None:
        owner_id = UUID(int=45)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        runner = _SessionRunnerStub(
            events=[
                RunnerQuestionAsked(
                    question="Fuer wen ist die Playlist?",
                    hint="Enge Zielgruppen machen das Deck spitzer.",
                    options=["Freunde", "Familie"],
                ),
                RunnerSuspendedForInput(
                    question="Welche Dekade?",
                    hint="Schmalere Jahrzehnte erhoehen die Wiedererkennbarkeit.",
                    options=["80er", "90er"],
                    is_last_question=True,
                ),
            ]
        )
        repository = FakeSessionRepository(session)
        service = _make_conversation_service(repository=repository, runner=runner)

        events = asyncio.run(
            _collect_events(
                service.send_message(
                    session_id=session.id,
                    user_id=owner_id,
                    content="baue eine playlist",
                )
            )
        )

        assert [
            question.question_text for question in session.onboarding_questions
        ] == [
            "Fuer wen ist die Playlist?",
            "Welche Dekade?",
        ]
        assert [question.hint for question in session.onboarding_questions] == [
            "Enge Zielgruppen machen das Deck spitzer.",
            "Schmalere Jahrzehnte erhoehen die Wiedererkennbarkeit.",
        ]
        assert [
            question.is_last_question for question in session.onboarding_questions
        ] == [
            False,
            True,
        ]
        suspended_events = [
            event for event in events if isinstance(event, SuspendedForInput)
        ]
        question_events = [
            event for event in events if isinstance(event, OnboardingQuestionAsked)
        ]
        assert len(question_events) == 1
        assert question_events[0].question == "Fuer wen ist die Playlist?"
        assert question_events[0].hint == "Enge Zielgruppen machen das Deck spitzer."
        assert question_events[0].options == (
            "Freunde",
            "Familie",
            DECIDE_FOR_ME_OPTION,
        )
        assert len(suspended_events) == 1
        assert suspended_events[0].question == "Welche Dekade?"
        assert (
            suspended_events[0].hint
            == "Schmalere Jahrzehnte erhoehen die Wiedererkennbarkeit."
        )
        assert suspended_events[0].options == ("80er", "90er", DECIDE_FOR_ME_OPTION)

    def test_onboarding_tool_call_events_are_not_persisted_or_emitted(self) -> None:
        owner_id = UUID(int=46)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        onboarding_call = PendingCall(
            id="call-onboarding",
            function=ToolFunction(
                name="ask_onboarding_question",
                arguments={"question": "Fuer wen ist die Playlist?"},
                is_onboarding_question=True,
            ),
        )
        runner = _SessionRunnerStub(
            events=[
                RunnerToolCallStarted(call=onboarding_call),
                RunnerToolCallCompleted(
                    tool_call_id="call-onboarding",
                    result="Frage gestellt",
                ),
                RunnerQuestionAsked(
                    question="Fuer wen ist die Playlist?",
                    options=["Freunde", "Familie"],
                ),
            ]
        )
        repository = FakeSessionRepository(session)
        service = _make_conversation_service(repository=repository, runner=runner)

        events = asyncio.run(
            _collect_events(
                service.send_message(
                    session_id=session.id,
                    user_id=owner_id,
                    content="baue eine playlist",
                )
            )
        )

        assert [
            entry for entry in session.entries if isinstance(entry, ToolCallSequence)
        ] == []
        assert not any(isinstance(event, ToolCallSequenceAdded) for event in events)
        assert not any(isinstance(event, ToolCallResolved) for event in events)
        question_events = [
            event for event in events if isinstance(event, OnboardingQuestionAsked)
        ]
        assert len(question_events) == 1
        assert question_events[0].question_id == session.onboarding_questions[0].id

    def test_submit_onboarding_answer_for_last_question_persists_without_advancing_phase(
        self,
    ) -> None:
        owner_id = UUID(int=47)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        question = session.add_onboarding_question(
            question_text="Letzte Frage?",
            options=("Ja",),
            is_last_question=True,
        )
        repository = FakeSessionRepository(session)
        service = _make_conversation_service(repository=repository)

        saved_session = asyncio.run(
            service.submit_onboarding_answer(
                session_id=session.id,
                user_id=owner_id,
                question_id=question.id,
                answer="Ja",
            )
        )

        assert question.is_answered is True
        assert session.phase == Phase.ONBOARDING
        assert saved_session is session
        assert repository.saved_sessions == [session]

    def test_complete_onboarding_advances_phase_and_streams_agent(
        self,
    ) -> None:
        owner_id = UUID(int=48)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        question = session.add_onboarding_question(
            question_text="Letzte Frage?",
            options=("Ja",),
            is_last_question=True,
        )
        session.answer_onboarding_question(question_id=question.id, answer="Ja")
        runner = _SessionRunnerStub(chunks=["Build"])
        repository = FakeSessionRepository(session)
        service = _make_conversation_service(repository=repository, runner=runner)

        events = asyncio.run(
            _collect_events(
                service.complete_onboarding(
                    session_id=session.id,
                    user_id=owner_id,
                )
            )
        )

        assert session.phase == Phase.BUILD
        assert isinstance(events[0], Snapshot)
        assert any(isinstance(event, AssistantMessageStarted) for event in events)
        assert isinstance(events[-1], AssistantMessageCompleted)
        assert runner.ran_sessions == [session]
        assert runner.ran_model_ids == [None]
        assert repository.saved_sessions == [session, session]

    def test_complete_onboarding_forwards_model_id_to_runner(self) -> None:
        owner_id = UUID(int=49)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        question = session.add_onboarding_question(
            question_text="Letzte Frage?",
            options=("Ja",),
            is_last_question=True,
        )
        session.answer_onboarding_question(question_id=question.id, answer="Ja")
        runner = _SessionRunnerStub(chunks=["Build"])
        repository = FakeSessionRepository(session)
        service = _make_conversation_service(repository=repository, runner=runner)

        asyncio.run(
            _collect_events(
                service.complete_onboarding(
                    session_id=session.id,
                    user_id=owner_id,
                    model_id="gpt-6-luna-US",
                )
            )
        )

        assert runner.ran_model_ids == ["gpt-6-luna-US"]

    def test_complete_onboarding_rejects_unanswered_questions(self) -> None:
        owner_id = UUID(int=50)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        session.add_onboarding_question(
            question_text="Fuer wen ist die Playlist?",
            options=("Freunde", "Familie"),
        )
        repository = FakeSessionRepository(session)
        service = _make_conversation_service(repository=repository)

        with pytest.raises(
            InvalidPhaseTransitionError,
            match="onboarding questions are unanswered",
        ):
            asyncio.run(
                _collect_events(
                    service.complete_onboarding(
                        session_id=session.id,
                        user_id=owner_id,
                    )
                )
            )

        assert session.phase == Phase.ONBOARDING
