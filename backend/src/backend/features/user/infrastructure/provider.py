from dishka import Provider, Scope, provide

from backend.features.user.application import UserService
from backend.features.user.domain import UserRepository
from backend.features.user.infrastructure.repository import SqlUserRepository


class UserProvider(Provider):
    user_repository = provide(
        SqlUserRepository, provides=UserRepository, scope=Scope.REQUEST
    )
    user_service = provide(UserService, scope=Scope.REQUEST)
