import logging
import re
from collections.abc import AsyncIterator
from contextlib import AbstractContextManager, AsyncExitStack, ExitStack, nullcontext
from copy import copy
from typing import override
from urllib.parse import quote, quote_plus
from uuid import uuid4

from canon import lifespan
from canon.integrations.logging import LogFormat, Logging, Redaction
from canon.lifecycle import ApplicationInfo, Integration
from canon.logging import register_secrets
from canon.observation import Activity, Observer, activate, observers
from pydantic import SecretStr
from pydantic_settings import BaseSettings

from backend.env import LoggingLevelSettings

_FIELDS = frozenset(vars(logging.makeLogRecord({}))) | {
    "requested",
    "added",
    "track_count",
    "concerns",
}
_PRIVATE_URL = re.compile(
    r"(?i)(?<=[?&])(?:code|state|q|query|access_token|refresh_token|client_secret)"
    r"=[^&\s]+"
)
_CREDENTIALS = re.compile(r"(?<=://)[^/@\s]*:[^/@\s]+@")


def application_logging() -> tuple[Integration, ...]:
    settings = LoggingLevelSettings()
    return (
        Logging(
            level=logging.getLevelNamesMapping()[settings.effective_log_level],
            format=LogFormat.CONSOLE if settings.is_dev else LogFormat.JSON,
            redaction=Redaction(patterns=(_PRIVATE_URL, _CREDENTIALS)),
        ),
        _Privacy(settings.env),
    )


class _Privacy(Integration):
    def __init__(self, environment: str) -> None:
        self._environment = environment

    def install(self, info: ApplicationInfo, stack: AsyncExitStack) -> Observer:
        fields = _Fields(info, self._environment)
        for handler in logging.getLogger().handlers:
            handler.addFilter(fields)
            stack.callback(handler.removeFilter, fields)
        return fields


@lifespan
async def server_logging() -> AsyncIterator[None]:
    with ExitStack() as stack:
        server = logging.getLogger("uvicorn")
        errors = logging.getLogger("uvicorn.error")
        access = logging.getLogger("uvicorn.access")
        stack.callback(setattr, server, "handlers", server.handlers)
        stack.callback(setattr, server, "propagate", server.propagate)
        stack.callback(setattr, access, "disabled", access.disabled)
        stack.callback(errors.setLevel, errors.level)
        server.handlers = [_ServerLogs()]
        server.propagate = False
        access.disabled = True
        errors.setLevel(logging.INFO)
        yield


class _ServerLogs(logging.Handler):
    def __init__(self) -> None:
        super().__init__(logging.INFO)
        self._observers = observers()

    def emit(self, record: logging.LogRecord) -> None:
        with activate(self._observers):
            logging.getLogger().handle(record)


class _Fields(logging.Filter, Observer):
    def __init__(self, info: ApplicationInfo, environment: str) -> None:
        super().__init__()
        self._info = info
        self._environment = environment
        self._instance_id = uuid4().hex

    @override
    def span(self, activity: Activity) -> AbstractContextManager[None]:
        return nullcontext()

    def resolved(self, value: object) -> None:
        if isinstance(value, BaseSettings):
            for field in vars(value).values():
                if isinstance(field, SecretStr):
                    secret = field.get_secret_value()
                    register_secrets(
                        SecretStr(quote(secret, safe="")), SecretStr(quote_plus(secret))
                    )

    def filter(self, record: logging.LogRecord) -> bool | logging.LogRecord:
        if self not in observers():
            return True
        if record.levelno < logging.WARNING and not record.name.startswith(
            ("canon", "backend", "agent", "uvicorn")
        ):
            return False
        safe = copy(record)
        for key in vars(record).keys() - _FIELDS:
            delattr(safe, key)
        safe.schema_version = 1
        safe.service_version = self._info.version
        safe.environment = self._environment
        safe.service_instance_id = self._instance_id
        if not isinstance(safe.msg, str):
            safe.msg = "[REDACTED]"
            safe.args = ()
        if safe.exc_info and (error := safe.exc_info[1]) is not None:
            safe.exception = f"{type(error).__name__}: {error}"
            safe.exc_info = None
        return safe
