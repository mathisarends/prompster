import logging

from backend.env import LoggingLevelSettings

_LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
_LIBRARIES_TOO_VERBOSE_BELOW_WARNING = (
    "httpx",
    "httpx2",
    "httpcore",
    "httpcore2",
    "openai",
    "websockets",
    "websockets.client",
    "spotifyify",
    "urllib3",
    "asyncio",
)


def setup_logging(settings: LoggingLevelSettings) -> None:
    logging.basicConfig(
        level=settings.effective_log_level,
        format=_LOG_FORMAT,
    )
    logging.getLogger().setLevel(settings.effective_log_level)
    logging.getLogger("backend").setLevel(settings.effective_log_level)

    for name in _LIBRARIES_TOO_VERBOSE_BELOW_WARNING:
        logging.getLogger(name).setLevel(logging.WARNING)
