from uuid import UUID

from fastapi import Query, Response, status
from fastapi_canon import APIRouter, CanonResponse, Inject

from backend.features.session.application import (
    Conversation,
    ResolveImageUrls,
    Sessions,
)
from backend.features.session.presentation.errors import (
    INVALID_SESSION_PHASE_TRANSITION_ERROR,
    SESSION_ACCESS_DENIED_ERROR,
    SESSION_NOT_FOUND_ERROR,
    USER_CURATION_EVENT_ALREADY_CONSUMED_ERROR,
    USER_CURATION_EVENT_MISSING_TRACK_YEAR_ERROR,
    USER_CURATION_EVENT_NOT_FOUND_ERROR,
)
from backend.features.session.presentation.schema import (
    EntryKindSchema,
    SessionResponse,
)
from backend.features.session.presentation.sessions.mapper import (
    present_session,
    to_session_summary_list_response,
)
from backend.features.session.presentation.sessions.schema import (
    SessionSummaryListResponse,
    SessionUpdateRequest,
    SubmitOnboardingAnswerRequest,
)
from backend.shared.authentication import AuthenticatedUser

sessions_router = APIRouter(
    prefix="/sessions",
    tags=["sessions"],
)


@sessions_router.get(
    "",
    response_model=SessionSummaryListResponse,
    status_code=status.HTTP_200_OK,
    operation_id="list_sessions",
)
async def list_sessions(
    current_user: Inject[AuthenticatedUser],
    service: Inject[Sessions],
    q: str | None = Query(default=None, min_length=1, max_length=120),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> SessionSummaryListResponse:
    items = await service.list(
        owner_id=current_user.id,
        query=q,
        limit=limit,
        offset=offset,
    )

    return to_session_summary_list_response(items)


@sessions_router.get(
    "/{session_id}",
    response_model=SessionResponse,
    status_code=status.HTTP_200_OK,
    operation_id="get_session",
    raises=(
        SESSION_NOT_FOUND_ERROR,
        SESSION_ACCESS_DENIED_ERROR,
    ),
)
async def get_session_by_id(
    session_id: UUID,
    current_user: Inject[AuthenticatedUser],
    service: Inject[Sessions],
    resolve_image_urls: Inject[ResolveImageUrls],
) -> SessionResponse:
    session = await service.get_by_id(
        session_id=session_id,
        user_id=current_user.id,
    )
    return await present_session(session, resolve_image_urls)


@sessions_router.post(
    "",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="create_session",
)
async def create_session(
    current_user: Inject[AuthenticatedUser],
    service: Inject[Sessions],
    resolve_image_urls: Inject[ResolveImageUrls],
) -> SessionResponse:
    session = await service.create(
        owner_id=current_user.id,
    )
    return await present_session(session, resolve_image_urls)


@sessions_router.post(
    "/{session_id}/onboarding-answer",
    response_model=SessionResponse,
    status_code=status.HTTP_200_OK,
    operation_id="submit_onboarding_answer",
    raises=(
        SESSION_NOT_FOUND_ERROR,
        SESSION_ACCESS_DENIED_ERROR,
        INVALID_SESSION_PHASE_TRANSITION_ERROR,
    ),
)
async def submit_onboarding_answer(
    session_id: UUID,
    current_user: Inject[AuthenticatedUser],
    body: SubmitOnboardingAnswerRequest,
    service: Inject[Conversation],
    resolve_image_urls: Inject[ResolveImageUrls],
) -> SessionResponse:
    session = await service.submit_onboarding_answer(
        session_id=session_id,
        user_id=current_user.id,
        question_id=body.question_id,
        answer=body.answer,
        answers=body.answers,
    )
    return await present_session(session, resolve_image_urls)


@sessions_router.patch(
    "/{session_id}",
    response_model=SessionResponse,
    status_code=status.HTTP_200_OK,
    operation_id="update_session",
    raises=(
        SESSION_NOT_FOUND_ERROR,
        SESSION_ACCESS_DENIED_ERROR,
    ),
)
async def update_session(
    session_id: UUID,
    current_user: Inject[AuthenticatedUser],
    body: SessionUpdateRequest,
    service: Inject[Sessions],
    resolve_image_urls: Inject[ResolveImageUrls],
) -> SessionResponse:
    session = await service.update(
        session_id=session_id,
        user_id=current_user.id,
        title=body.title,
    )
    return await present_session(session, resolve_image_urls)


@sessions_router.post(
    "/{session_id}/star",
    response_model=SessionResponse,
    status_code=status.HTTP_200_OK,
    operation_id="star_session",
    raises=(
        SESSION_NOT_FOUND_ERROR,
        SESSION_ACCESS_DENIED_ERROR,
    ),
)
async def star_session(
    session_id: UUID,
    current_user: Inject[AuthenticatedUser],
    service: Inject[Sessions],
    resolve_image_urls: Inject[ResolveImageUrls],
) -> SessionResponse:
    session = await service.star(
        session_id=session_id,
        user_id=current_user.id,
    )
    return await present_session(session, resolve_image_urls)


@sessions_router.post(
    "/{session_id}/unstar",
    response_model=SessionResponse,
    status_code=status.HTTP_200_OK,
    operation_id="unstar_session",
    raises=(
        SESSION_NOT_FOUND_ERROR,
        SESSION_ACCESS_DENIED_ERROR,
    ),
)
async def unstar_session(
    session_id: UUID,
    current_user: Inject[AuthenticatedUser],
    service: Inject[Sessions],
    resolve_image_urls: Inject[ResolveImageUrls],
) -> SessionResponse:
    session = await service.unstar(
        session_id=session_id,
        user_id=current_user.id,
    )
    return await present_session(session, resolve_image_urls)


@sessions_router.delete(
    "/{session_id}",
    operation_id="delete_session",
    raises=(
        SESSION_NOT_FOUND_ERROR,
        SESSION_ACCESS_DENIED_ERROR,
    ),
    response=CanonResponse.empty(),
)
async def delete_session(
    session_id: UUID,
    current_user: Inject[AuthenticatedUser],
    service: Inject[Sessions],
) -> Response:
    await service.delete(session_id=session_id, user_id=current_user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@sessions_router.post(
    "/{session_id}/curation-events/{event_id}/restore",
    response_model=SessionResponse,
    status_code=status.HTTP_200_OK,
    operation_id="restore_user_curation_event",
    raises=(
        SESSION_NOT_FOUND_ERROR,
        SESSION_ACCESS_DENIED_ERROR,
        USER_CURATION_EVENT_NOT_FOUND_ERROR,
        USER_CURATION_EVENT_ALREADY_CONSUMED_ERROR,
        USER_CURATION_EVENT_MISSING_TRACK_YEAR_ERROR,
    ),
)
async def restore_session_user_curation_event(
    session_id: UUID,
    event_id: UUID,
    current_user: Inject[AuthenticatedUser],
    service: Inject[Sessions],
    resolve_image_urls: Inject[ResolveImageUrls],
) -> SessionResponse:
    session = await service.restore_user_curation_event(
        session_id=session_id,
        user_id=current_user.id,
        event_id=event_id,
    )
    return await present_session(session, resolve_image_urls)


session_schema_router = APIRouter(
    prefix="/sessions",
    tags=["session_schemas"],
)


@session_schema_router.get(
    "/entries/kind/schema",
    response_model=EntryKindSchema,
    status_code=status.HTTP_200_OK,
    operation_id="get_session_entry_kind_schema",
)
async def get_session_entry_kind_schema() -> EntryKindSchema:
    return EntryKindSchema("user_message")
