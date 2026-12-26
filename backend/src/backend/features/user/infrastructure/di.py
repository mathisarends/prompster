from dishka import Provider, Scope, provide

from backend.features.user.application import UserService


class UserProvider(Provider):
    user_service = provide(UserService, scope=Scope.REQUEST)
