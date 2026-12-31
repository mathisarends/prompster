from fastapi import Query, status
from fastapi_canon import Inject, Router

from backend.features.session.application import (
    ResolveImageUrls,
    Sessions,
)
from backend.features.session.presentation.mappers.sessions import (
    present_session,
    to_session_summary_list_response,
)
from backend.features.session.presentation.schemas.session import (
    SessionResponse,
)
from backend.features.session.presentation.schemas.sessions import (
    SessionSummaryListResponse,
)
from backend.shared.authentication import AuthenticatedUser

router = Router(
    namespace="session",
    prefix="/sessions",
    tags=["sessions"],
)


@router.get("", name="list")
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


@router.post("", status_code=status.HTTP_201_CREATED)
async def create(
    current_user: Inject[AuthenticatedUser],
    service: Inject[Sessions],
    resolve_image_urls: Inject[ResolveImageUrls],
) -> SessionResponse:
    session = await service.create(
        owner_id=current_user.id,
    )
    return await present_session(session, resolve_image_urls)
