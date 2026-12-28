from collections.abc import Callable

from dishka import Provider, Scope, make_async_container
from fastapi_canon import Scoped


def scoped[ServiceT](provides: type[ServiceT], service: ServiceT) -> Scoped[ServiceT]:
    return scoped_from(provides, lambda: service)


def scoped_from[ServiceT](
    provides: type[ServiceT], build: Callable[[], ServiceT]
) -> Scoped[ServiceT]:
    provider = Provider(scope=Scope.REQUEST)
    provider.provide(build, provides=provides)
    return Scoped(make_async_container(provider), provides)
