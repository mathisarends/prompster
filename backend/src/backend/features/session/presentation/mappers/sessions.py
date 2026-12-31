from backend.features.session.application import (
    ResolveImageUrls,
    Summary,
)
from backend.features.session.domain import Session
from backend.features.session.presentation.mappers.session import to_session_response
from backend.features.session.presentation.schemas.session import SessionResponse
from backend.features.session.presentation.schemas.sessions import (
    SessionSummaryListResponse,
    SessionSummaryResponse,
)


async def present_session(
    session: Session, resolve_image_urls: ResolveImageUrls
) -> SessionResponse:
    urls = await resolve_image_urls(session=session)
    return to_session_response(session, image_urls_by_storage_key=urls)


def to_session_summary_list_response(
    items: list[Summary],
) -> SessionSummaryListResponse:
    summaries = [_to_session_summary_response(item) for item in items]
    return SessionSummaryListResponse(
        items=summaries,
    )


def _to_session_summary_response(session: Summary) -> SessionSummaryResponse:
    return SessionSummaryResponse(
        id=session.id,
        title=session.title,
        is_starred=session.is_starred,
        created_at=session.created_at,
        last_activity_at=session.last_activity_at,
        cover_urls=list(session.cover_urls),
    )
