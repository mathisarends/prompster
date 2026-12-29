from typing import Annotated

from canon import Feature, contract, inject
from canon.integrations import http
from fastapi import Query, status

from backend.features.session.application import (
    Conversation,
    ResolveImageUrls,
    Sessions,
)
from backend.features.session.presentation.errors import (
    PLAYLIST_TRACK_LIMIT_EXCEEDED_ERROR,
    PLAYLIST_TRACK_NOT_FOUND_ERROR,
    SESSION_ACCESS_DENIED_ERROR,
    SESSION_NOT_FOUND_ERROR,
    USER_CURATION_EVENT_ALREADY_CONSUMED_ERROR,
    USER_CURATION_EVENT_MISSING_TRACK_YEAR_ERROR,
    USER_CURATION_EVENT_NOT_FOUND_ERROR,
)
from backend.features.session.presentation.identifiers import SessionId
from backend.features.session.presentation.playlist import UserCurationEventId
from backend.features.session.presentation.schema import (
    EntryKindSchema,
    SessionResponse,
)
from backend.features.session.presentation.sessions.mapper import (
    present_session,
    to_session_summary_list_response,
)
from backend.features.session.presentation.sessions.schema import (
    ActiveRunResponse,
    SessionSummaryListResponse,
    SessionUpdateRequest,
    SubmitOnboardingAnswerRequest,
)
from backend.presentation.authentication import Authentication
from backend.shared.authentication import AuthenticatedUser


class SessionCollection(Feature, name="session", requires=Authentication.signed_in):
    @http.get("/api/v1/sessions")
    @contract(name="list")
    async def list_sessions(
        self,
        q: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
        limit: Annotated[int, Query(ge=1, le=200)] = 50,
        offset: Annotated[int, Query(ge=0)] = 0,
        *,
        current_user: AuthenticatedUser = inject(),
        service: Sessions = inject(),
    ) -> SessionSummaryListResponse:
        items = await service.list(
            owner_id=current_user.id,
            query=q,
            limit=limit,
            offset=offset,
        )

        return to_session_summary_list_response(items)

    @http.post("/api/v1/sessions", status_code=status.HTTP_201_CREATED)
    async def create(
        self,
        *,
        current_user: AuthenticatedUser = inject(),
        service: Sessions = inject(),
        resolve_image_urls: ResolveImageUrls = inject(),
    ) -> SessionResponse:
        session = await service.create(
            owner_id=current_user.id,
        )
        return await present_session(session, resolve_image_urls)

    @http.get("/api/v1/sessions/entries/kind/schema")
    async def get_entry_kind_schema(self) -> EntryKindSchema:
        return EntryKindSchema("user_message")


class SessionDetails(
    Feature,
    name="session",
    requires=Authentication.signed_in,
    raises=[SESSION_NOT_FOUND_ERROR, SESSION_ACCESS_DENIED_ERROR],
):
    current_user = inject(AuthenticatedUser)

    @http.get("/api/v1/sessions/{session_id}")
    async def get(
        self,
        session_id: SessionId,
        *,
        service: Sessions = inject(),
        resolve_image_urls: ResolveImageUrls = inject(),
    ) -> SessionResponse:
        session = await service.get_by_id(
            session_id=session_id,
            user_id=self.current_user.id,
        )
        return await present_session(session, resolve_image_urls)

    @http.get("/api/v1/sessions/{session_id}/run")
    async def get_active_run(
        self, session_id: SessionId, *, service: Conversation = inject()
    ) -> ActiveRunResponse:
        run = await service.find_run(
            session_id=session_id, user_id=self.current_user.id
        )
        return ActiveRunResponse(run_id=run.id if run is not None else None)

    @http.post("/api/v1/sessions/{session_id}/onboarding-answer")
    async def submit_onboarding_answer(
        self,
        session_id: SessionId,
        body: SubmitOnboardingAnswerRequest,
        *,
        service: Conversation = inject(),
        resolve_image_urls: ResolveImageUrls = inject(),
    ) -> SessionResponse:
        session = await service.submit_onboarding_answer(
            session_id=session_id,
            user_id=self.current_user.id,
            question_id=body.question_id,
            answer=body.answer,
            answers=body.answers,
        )
        return await present_session(session, resolve_image_urls)

    @http.patch("/api/v1/sessions/{session_id}")
    async def update(
        self,
        session_id: SessionId,
        body: SessionUpdateRequest,
        *,
        service: Sessions = inject(),
        resolve_image_urls: ResolveImageUrls = inject(),
    ) -> SessionResponse:
        session = await service.update(
            session_id=session_id,
            user_id=self.current_user.id,
            title=body.title,
        )
        return await present_session(session, resolve_image_urls)

    @http.post("/api/v1/sessions/{session_id}/star")
    async def star(
        self,
        session_id: SessionId,
        *,
        service: Sessions = inject(),
        resolve_image_urls: ResolveImageUrls = inject(),
    ) -> SessionResponse:
        session = await service.star(
            session_id=session_id,
            user_id=self.current_user.id,
        )
        return await present_session(session, resolve_image_urls)

    @http.post("/api/v1/sessions/{session_id}/unstar")
    async def unstar(
        self,
        session_id: SessionId,
        *,
        service: Sessions = inject(),
        resolve_image_urls: ResolveImageUrls = inject(),
    ) -> SessionResponse:
        session = await service.unstar(
            session_id=session_id,
            user_id=self.current_user.id,
        )
        return await present_session(session, resolve_image_urls)

    @http.delete(
        "/api/v1/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT
    )
    async def delete(
        self, session_id: SessionId, *, service: Sessions = inject()
    ) -> None:
        await service.delete(session_id=session_id, user_id=self.current_user.id)

    @http.post("/api/v1/sessions/{session_id}/curation-events/{event_id}/restore")
    @contract(
        raises=[
            PLAYLIST_TRACK_LIMIT_EXCEEDED_ERROR,
            PLAYLIST_TRACK_NOT_FOUND_ERROR,
            USER_CURATION_EVENT_NOT_FOUND_ERROR,
            USER_CURATION_EVENT_ALREADY_CONSUMED_ERROR,
            USER_CURATION_EVENT_MISSING_TRACK_YEAR_ERROR,
        ]
    )
    async def restore_curation_event(
        self,
        session_id: SessionId,
        event_id: UserCurationEventId,
        *,
        service: Sessions = inject(),
        resolve_image_urls: ResolveImageUrls = inject(),
    ) -> SessionResponse:
        session = await service.restore_user_curation_event(
            session_id=session_id,
            user_id=self.current_user.id,
            event_id=event_id,
        )
        return await present_session(session, resolve_image_urls)
