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
)
from backend.features.session.presentation.routers.playlist import router as playlist
from backend.features.session.presentation.schemas.playlist import UserCurationEventId
from backend.features.session.presentation.schemas.session import (
    SessionResponse,
)
from backend.features.session.presentation.schemas.sessions import (
    ActiveRunResponse,
    SessionUpdateRequest,
    SubmitOnboardingAnswerRequest,
)
from backend.shared.authentication import AuthenticatedUser

router = Router(
    namespace="session",
    prefix="/sessions/{session_id}",
    tags=["sessions"],
    raises=[SESSION_NOT_FOUND_ERROR, SESSION_ACCESS_DENIED_ERROR],
    include=[playlist],
)


@router.get("")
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


@router.get("/run")
async def get_active_run(
    session_id: SessionId,
    current_user: Inject[AuthenticatedUser],
    service: Inject[Conversation],
) -> ActiveRunResponse:
    run = await service.find_run(session_id=session_id, user_id=current_user.id)
    return ActiveRunResponse(run_id=run.id if run is not None else None)


@router.post("/onboarding-answer")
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


@router.patch("")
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


@router.post("/star")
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


@router.post("/unstar")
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


@router.delete("", response=CanonResponse.empty())
async def delete(
    session_id: SessionId,
    current_user: Inject[AuthenticatedUser],
    service: Inject[Sessions],
) -> None:
    await service.delete(session_id=session_id, user_id=current_user.id)


@router.post(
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
