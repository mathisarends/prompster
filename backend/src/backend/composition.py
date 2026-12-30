from importlib.metadata import version

from canon import Application
from dishka import Provider

from backend.features.auth.infrastructure.di import AuthProvider
from backend.features.auth.presentation import Auth
from backend.features.health.infrastructure import HealthProvider
from backend.features.health.presentation import System
from backend.features.llm.infrastructure import LLMFeatureProvider
from backend.features.llm.presentation import LLMOptions
from backend.features.oauth_connections.infrastructure import OAuthConnectionsProvider
from backend.features.oauth_connections.presentation import SpotifyAccount
from backend.features.session.infrastructure.di import (
    SessionApiProvider,
    SessionProvider,
    TurnProvider,
)
from backend.features.session.presentation import (
    ImageAttachments,
    Playlist,
    SessionCollection,
    SessionDetails,
    SessionStreams,
    TurnWorker,
)
from backend.features.spotify.infrastructure.di import (
    SpotifyClientProvider,
    SpotifyProvider,
)
from backend.features.spotify.presentation import Spotify
from backend.features.user.infrastructure.di import UserProvider
from backend.features.user.presentation import Users
from backend.logging_setup import application_logging, server_logging
from backend.platform.database.di import DatabaseProvider
from backend.platform.redis.di import StreamsProvider
from backend.platform.storage.di import ObjectStorageProvider


def create_api() -> Application:
    return Application(
        *application_logging(),
        *_shared(),
        server_logging,
        HealthProvider(),
        System,
        AuthProvider(),
        Auth,
        UserProvider(),
        Users,
        OAuthConnectionsProvider(),
        SpotifyAccount,
        SpotifyProvider(),
        Spotify,
        LLMOptions,
        SessionApiProvider(),
        SessionCollection,
        SessionDetails,
        ImageAttachments,
        Playlist,
        SessionStreams,
        name="prompster",
        version=version("backend"),
    )


def create_runner() -> Application:
    return Application(
        *application_logging(),
        *_shared(),
        TurnProvider(),
        TurnWorker,
        name="prompster-runner",
        version=version("backend"),
    )


def _shared() -> tuple[Provider, ...]:
    return (
        DatabaseProvider(),
        ObjectStorageProvider(),
        StreamsProvider(),
        LLMFeatureProvider(),
        SpotifyClientProvider(),
        SessionProvider(),
    )
