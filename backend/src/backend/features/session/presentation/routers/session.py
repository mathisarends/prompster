from fastapi import Query, status
from fastapi_canon import CanonResponse, Inject, Router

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
from backend.features.session.presentation.mappers.sessions import (
    present_session,
    to_session_summary_list_response,
)
from backend.features.session.presentation.routers.playlist import router as playlist
from backend.features.session.presentation.schemas.playlist import UserCurationEventId
from backend.features.session.presentation.schemas.session import (
    EntryKindSchema,
    SessionResponse,
)
from backend.features.session.presentation.schemas.sessions import (
    ActiveRunResponse,
    SessionSummaryListResponse,
    SessionUpdateRequest,
    SubmitOnboardingAnswerRequest,
)
from backend.shared.authentication import AuthenticatedUser

sessions_router = Router(
    namespace="session",
    prefix="/sessions",
    tags=["sessions"],
)


@sessions_router.get("", name="list")
async def list_sessions(
    current_user: Inject[AuthenticatedUser],
    service: Inject[Sessions],
    q: str | None = Query(default=None, min_length=1, max_length=120),
    *,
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


@sessions_router.post("", status_code=status.HTTP_201_CREATED)
async def create(
    current_user: Inject[AuthenticatedUser],
    service: Inject[Sessions],
    resolve_image_urls: Inject[ResolveImageUrls],
) -> SessionResponse:
    session = await service.create(
        owner_id=current_user.id,
    )
    return await present_session(session, resolve_image_urls)


session_router = Router(
    namespace="session",
    prefix="/sessions/{session_id}",
    tags=["sessions"],
    raises=[SESSION_NOT_FOUND_ERROR, SESSION_ACCESS_DENIED_ERROR],
    include=[playlist],
)


@session_router.get("")
async def get(
    session_id: SessionId,
    current_user: Inject[AuthenticatedUser],
    service: Inject[Sessions],
    *,
    resolve_image_urls: Inject[ResolveImageUrls],
) -> SessionResponse:
    session = await service.get_by_id(
        session_id=session_id,
        user_id=current_user.id,
    )
    return await present_session(session, resolve_image_urls)


@session_router.get("/run")
async def get_active_run(
    session_id: SessionId,
    current_user: Inject[AuthenticatedUser],
    service: Inject[Conversation],
) -> ActiveRunResponse:
    run = await service.find_run(session_id=session_id, user_id=current_user.id)
    return ActiveRunResponse(run_id=run.id if run is not None else None)


@session_router.post("/onboarding-answer")
async def submit_onboarding_answer(
    session_id: SessionId,
    current_user: Inject[AuthenticatedUser],
    body: SubmitOnboardingAnswerRequest,
    *,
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


@session_router.patch("")
async def update(
    session_id: SessionId,
    current_user: Inject[AuthenticatedUser],
    body: SessionUpdateRequest,
    *,
    service: Inject[Sessions],
    resolve_image_urls: Inject[ResolveImageUrls],
) -> SessionResponse:
    session = await service.update(
        session_id=session_id,
        user_id=current_user.id,
        title=body.title,
    )
    return await present_session(session, resolve_image_urls)


@session_router.post("/star")
async def star(
    session_id: SessionId,
    current_user: Inject[AuthenticatedUser],
    service: Inject[Sessions],
    *,
    resolve_image_urls: Inject[ResolveImageUrls],
) -> SessionResponse:
    session = await service.star(
        session_id=session_id,
        user_id=current_user.id,
    )
    return await present_session(session, resolve_image_urls)


@session_router.post("/unstar")
async def unstar(
    session_id: SessionId,
    current_user: Inject[AuthenticatedUser],
    service: Inject[Sessions],
    *,
    resolve_image_urls: Inject[ResolveImageUrls],
) -> SessionResponse:
    session = await service.unstar(
        session_id=session_id,
        user_id=current_user.id,
    )
    return await present_session(session, resolve_image_urls)


@session_router.delete("", response=CanonResponse.empty())
async def delete(
    session_id: SessionId,
    current_user: Inject[AuthenticatedUser],
    service: Inject[Sessions],
) -> None:
    await service.delete(session_id=session_id, user_id=current_user.id)


@session_router.post(
    "/curation-events/{event_id}/restore",
    raises=[
        PLAYLIST_TRACK_LIMIT_EXCEEDED_ERROR,
        PLAYLIST_TRACK_NOT_FOUND_ERROR,
        USER_CURATION_EVENT_NOT_FOUND_ERROR,
        USER_CURATION_EVENT_ALREADY_CONSUMED_ERROR,
        USER_CURATION_EVENT_MISSING_TRACK_YEAR_ERROR,
    ],
)
async def restore_curation_event(
    session_id: SessionId,
    event_id: UserCurationEventId,
    current_user: Inject[AuthenticatedUser],
    *,
    service: Inject[Sessions],
    resolve_image_urls: Inject[ResolveImageUrls],
) -> SessionResponse:
    session = await service.restore_user_curation_event(
        session_id=session_id,
        user_id=current_user.id,
        event_id=event_id,
    )
    return await present_session(session, resolve_image_urls)


session_schema_router = Router(
    namespace="session",
    prefix="/sessions",
    tags=["session_schemas"],
)


@session_schema_router.get("/entries/kind/schema")
async def get_entry_kind_schema() -> EntryKindSchema:
    return EntryKindSchema("user_message")
