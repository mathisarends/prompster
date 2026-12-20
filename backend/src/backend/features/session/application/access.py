from uuid import UUID

from backend.features.session.domain import Session, SessionRepository


async def get_authorized_session(
    repository: SessionRepository, *, session_id: UUID, user_id: UUID
) -> Session:
    session = await repository.get_by_id(session_id=session_id)
    session.has_access(user_id)
    return session
