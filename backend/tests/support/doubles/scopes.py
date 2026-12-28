from dishka import Provider, Scope, make_async_container
from fastapi_canon import Scoped


def scoped[ServiceT](provides: type[ServiceT], service: ServiceT) -> Scoped[ServiceT]:
    provider = Provider(scope=Scope.REQUEST)
    provider.provide(lambda: service, provides=provides)
    return Scoped(make_async_container(provider), provides)
