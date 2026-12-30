from dishka import Provider, Scope, provide

from backend.features.user.domain import UserRepository
from backend.features.user.infrastructure.repository import SqlUserRepository


class UserProvider(Provider):
    users = provide(SqlUserRepository, provides=UserRepository, scope=Scope.REQUEST)
