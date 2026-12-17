from uuid import UUID

from backend.features.user.domain import (
    AuthIdentity,
    AuthProvider,
    User,
    UserRepository,
)


class FakeUserRepository(UserRepository):
    def __init__(self, user: User | None = None, *, session_count: int = 0) -> None:
        self.user = user
        self.identity: AuthIdentity | None = None
        self._session_count = session_count

    async def get_by_id(self, *, user_id: UUID) -> User | None:
        return self.user if self._holds(user_id) else None

    async def delete_by_id(self, *, user_id: UUID) -> bool:
        if not self._holds(user_id):
            return False
        self.user = None
        return True

    async def count_sessions_for_user(self, *, user_id: UUID) -> int:
        return self._session_count if self._holds(user_id) else 0

    async def get_by_auth_identity(
        self, *, provider: AuthProvider, subject: str
    ) -> User | None:
        if self.identity is None:
            return None
        if (self.identity.provider, self.identity.subject) != (provider, subject):
            return None
        return self.user

    async def create(self, *, user: User) -> User:
        self.user = user
        return user

    async def update(self, *, user: User) -> User:
        self.user = user
        return user

    async def create_with_auth_identity(
        self, *, user: User, auth_identity: AuthIdentity
    ) -> User:
        self.user = user
        self.identity = auth_identity
        return user

    def _holds(self, user_id: UUID) -> bool:
        return self.user is not None and self.user.id == user_id
