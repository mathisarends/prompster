import asyncio
from datetime import UTC, datetime
from typing import cast
from uuid import UUID

from doubles.sessions import FakeMessageAttachmentStore

from backend.features.session.application import (
    Conversation,
    ResolveImageUrls,
    Run,
    RunKind,
    Sessions,
)
from backend.features.session.domain import (
    ImageAttachment,
    Session,
    UserCurationEvent,
    UserCurationEventType,
)
from backend.features.session.presentation.routers.session import (
    create,
    get,
    get_active_run,
    restore_curation_event,
    submit_onboarding_answer,
)
from backend.features.session.presentation.schemas.playlist import (
    UserCurationEventTypeResponse,
)
from backend.features.session.presentation.schemas.sessions import (
    SubmitOnboardingAnswerRequest,
)
from backend.shared.authentication import AuthenticatedUser

_TEST_TIME = datetime(2024, 1, 1, tzinfo=UTC)


def _signed_in(user_id: UUID) -> AuthenticatedUser:
    return AuthenticatedUser(
        id=user_id, access_expires_at=datetime(2100, 1, 1, tzinfo=UTC)
    )


class _SessionServiceStub:
    def __init__(self, session: Session) -> None:
        self._session = session
        self.received_session_id: UUID | None = None
        self.received_user_id: UUID | None = None
        self.received_owner_id: UUID | None = None
        self.received_restore_event_id: UUID | None = None

    async def get_by_id(self, *, session_id: UUID, user_id: UUID) -> Session:
        self.received_session_id = session_id
        self.received_user_id = user_id
        return self._session

    async def create(self, *, owner_id: UUID) -> Session:
        self.received_owner_id = owner_id
        return self._session

    async def restore_user_curation_event(
        self, *, session_id: UUID, user_id: UUID, event_id: UUID
    ) -> Session:
        self.received_session_id = session_id
        self.received_user_id = user_id
        self.received_restore_event_id = event_id
        self._session.restore_user_curation_event(event_id=event_id)
        return self._session


class _SessionConversationServiceStub:
    def __init__(self, running: Run | None = None) -> None:
        self._running = running
        self.received_session_id: UUID | None = None
        self.received_user_id: UUID | None = None
        self.received_question_id: UUID | None = None
        self.received_answer: str | None = None
        self.received_answers: list[str] | None = None

    async def find_run(self, *, session_id: UUID, user_id: UUID) -> Run | None:
        self.received_session_id = session_id
        self.received_user_id = user_id
        return self._running

    async def submit_onboarding_answer(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        question_id: UUID,
        answer: str | None,
        answers: list[str] | None = None,
    ) -> Session:
        self.received_session_id = session_id
        self.received_user_id = user_id
        self.received_question_id = question_id
        self.received_answer = answer
        self.received_answers = answers
        return Session.restore(
            title="Session",
            entries=[],
            owner_id=user_id,
            id=session_id,
            created_at=_TEST_TIME,
        )


class TestGetActiveRunRoute:
    def test_names_the_turn_that_is_running_for_the_session(self) -> None:
        session_id = UUID(int=2)
        running = Run(id=UUID(int=20), session_id=session_id, kind=RunKind.MESSAGE)
        service = _SessionConversationServiceStub(running)

        response = asyncio.run(
            get_active_run(
                session_id=session_id,
                current_user=_signed_in(UUID(int=1)),
                service=cast(Conversation, service),
            )
        )

        assert response.run_id == running.id
        assert service.received_session_id == session_id
        assert service.received_user_id == UUID(int=1)

    def test_names_no_turn_for_an_idle_session(self) -> None:
        response = asyncio.run(
            get_active_run(
                session_id=UUID(int=2),
                current_user=_signed_in(UUID(int=1)),
                service=cast(Conversation, _SessionConversationServiceStub()),
            )
        )

        assert response.run_id is None


class TestGetSessionByIdRoute:
    def test_returns_unconsumed_user_curation_events_only(self) -> None:
        session_id = UUID(int=2)
        user_id = UUID(int=3)
        consumed_track_id = UUID(int=4)
        unconsumed_track_id = UUID(int=5)

        consumed_event = UserCurationEvent.create(
            event_type=UserCurationEventType.TRACK_ADDED,
            track_id=consumed_track_id,
            track_title="Consumed",
            track_artist="Artist A",
            consumed=True,
        )
        unconsumed_event = UserCurationEvent.create(
            event_type=UserCurationEventType.TRACK_REMOVED,
            track_id=unconsumed_track_id,
            track_title="Unconsumed",
            track_artist="Artist B",
            track_year=2006,
            consumed=False,
        )

        session = Session.restore(
            id=session_id,
            created_at=_TEST_TIME,
            title="Session",
            entries=[],
            owner_id=user_id,
            user_curation_events=[consumed_event, unconsumed_event],
        )
        service = _SessionServiceStub(session=session)

        response = asyncio.run(
            get(
                session_id=session_id,
                current_user=_signed_in(user_id),
                service=cast(Sessions, service),
                resolve_image_urls=ResolveImageUrls(FakeMessageAttachmentStore()),
            )
        )

        assert service.received_session_id == session_id
        assert service.received_user_id == user_id
        assert len(response.unconsumed_user_curation_events) == 1
        assert response.unconsumed_user_curation_events[0].id == unconsumed_event.id
        assert (
            response.unconsumed_user_curation_events[0].event_type
            == UserCurationEventTypeResponse.TRACK_REMOVED
        )

    def test_returns_signed_image_attachment_urls(self) -> None:
        session_id = UUID(int=6)
        user_id = UUID(int=7)
        storage_key = f"users/{user_id}/chat/{session_id}/image.png"
        session = Session.restore(
            id=session_id,
            created_at=_TEST_TIME,
            title="Session",
            entries=[],
            owner_id=user_id,
        )
        session.add_user_message(
            content="See image",
            image_attachments=[
                ImageAttachment.create(
                    storage_key=storage_key,
                    content_type="image/png",
                    file_name="image.png",
                    size_bytes=123,
                )
            ],
        )
        service = _SessionServiceStub(session=session)
        attachment_store = FakeMessageAttachmentStore()

        response = asyncio.run(
            get(
                session_id=session_id,
                current_user=_signed_in(user_id),
                service=cast(Sessions, service),
                resolve_image_urls=ResolveImageUrls(attachment_store),
            )
        )

        first_entry = response.entries[0]
        assert first_entry.kind == "user_message"
        assert first_entry.image_attachments == [f"https://example.com/{storage_key}"]
        assert attachment_store.signed_url_requests == [(storage_key, 86_400)]


class TestCreateSessionRoute:
    def test_creates_empty_session(self) -> None:
        user_id = UUID(int=8)
        session = Session.create(
            title="",
            owner_id=user_id,
        )
        service = _SessionServiceStub(session=session)

        response = asyncio.run(
            create(
                current_user=_signed_in(user_id),
                service=cast(Sessions, service),
                resolve_image_urls=ResolveImageUrls(FakeMessageAttachmentStore()),
            )
        )

        assert service.received_owner_id == user_id
        assert response.id == session.id
        assert response.title == ""


class TestSubmitOnboardingAnswerRoute:
    def test_routes_answer_to_conversation_service(self) -> None:
        session_id = UUID(int=16)
        user_id = UUID(int=17)
        question_id = UUID(int=18)
        service = _SessionConversationServiceStub()

        response = asyncio.run(
            submit_onboarding_answer(
                session_id=session_id,
                current_user=_signed_in(user_id),
                body=SubmitOnboardingAnswerRequest(
                    question_id=question_id,
                    answer="Freunde",
                ),
                service=cast(Conversation, service),
                resolve_image_urls=ResolveImageUrls(FakeMessageAttachmentStore()),
            )
        )

        assert service.received_session_id == session_id
        assert service.received_user_id == user_id
        assert service.received_question_id == question_id
        assert service.received_answer == "Freunde"
        assert service.received_answers == []
        assert response.id == session_id


class TestRestoreUserCurationEventRoute:
    def test_restores_event_and_returns_updated_session(self) -> None:
        session_id = UUID(int=9)
        user_id = UUID(int=10)
        session = Session.restore(
            id=session_id,
            created_at=_TEST_TIME,
            title="Session",
            entries=[],
            owner_id=user_id,
        )
        track = session.add_track(
            title="Starlight",
            artist="Muse",
            year=2006,
        )
        event = session.user_curation_events[0]
        service = _SessionServiceStub(session=session)

        response = asyncio.run(
            restore_curation_event(
                session_id=session_id,
                event_id=event.id,
                current_user=_signed_in(user_id),
                service=cast(Sessions, service),
                resolve_image_urls=ResolveImageUrls(FakeMessageAttachmentStore()),
            )
        )

        assert service.received_session_id == session_id
        assert service.received_user_id == user_id
        assert service.received_restore_event_id == event.id
        assert response.unconsumed_user_curation_events == []
        assert response.playlist is not None
        assert all(t.id != track.id for t in response.playlist.tracks)
