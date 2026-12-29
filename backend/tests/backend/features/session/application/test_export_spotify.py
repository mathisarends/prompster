import asyncio
from datetime import UTC, datetime
from uuid import UUID

import pytest
from doubles.scopes import scoped
from doubles.sessions import FakeSessionRepository
from doubles.users import FakeUserRepository

from backend.features.oauth_connections.application import (
    GetSpotifyAccessToken,
    SpotifyAccessToken,
    SpotifyConnectionNotFoundError,
    SpotifyTokenRevokedError,
)
from backend.features.session.application import (
    PlaylistMetadata,
    PlaylistMetadataGenerator,
    PlaylistMetadataTrack,
    SpotifyExport,
)
from backend.features.session.domain import (
    Session,
    SessionRepository,
    SpotifyConnectionRequiredError,
)
from backend.features.user.domain import SpotifyAccount, User, UserRepository

_TEST_TIME = datetime(2024, 1, 1, tzinfo=UTC)


class _MetadataGeneratorStub(PlaylistMetadataGenerator):
    def __init__(self) -> None:
        self.received_tracks: list[PlaylistMetadataTrack] | None = None

    async def generate(self, tracks: list[PlaylistMetadataTrack]) -> PlaylistMetadata:
        self.received_tracks = tracks
        return PlaylistMetadata(
            name="Roadtrip Mix",
            description="Night drive through city lights",
        )


class _SpotifyPlaylistCreatorStub:
    def __init__(self) -> None:
        self.created_calls: list[tuple[str, str, str]] = []
        self.updated_calls: list[tuple[str, str, str, str]] = []
        self.replaced_calls: list[tuple[str, str, list[str]]] = []

    async def create_private_playlist(
        self,
        *,
        access_token: str,
        name: str,
        description: str,
    ) -> str:
        self.created_calls.append((access_token, name, description))
        return "playlist-new"

    async def update_playlist_details(
        self,
        *,
        access_token: str,
        playlist_id: str,
        name: str,
        description: str,
    ) -> None:
        self.updated_calls.append((access_token, playlist_id, name, description))

    async def replace_playlist_tracks(
        self,
        *,
        access_token: str,
        playlist_id: str,
        track_uris: list[str],
    ) -> None:
        self.replaced_calls.append((access_token, playlist_id, track_uris))


class _TokenServiceStub:
    def __init__(
        self,
        *,
        token: SpotifyAccessToken | None = None,
        error: Exception | None = None,
    ) -> None:
        self._token = token or SpotifyAccessToken(
            access_token="token-123",
            expires_in=3600,
            scope="playlist-modify-private",
        )
        self._error = error
        self.received_user_id: UUID | None = None

    async def __call__(self, *, user_id: UUID) -> SpotifyAccessToken:
        self.received_user_id = user_id
        if self._error is not None:
            raise self._error
        return self._token


class TestSessionSpotifyPlaylistExporter:
    def test_export_creates_new_playlist_with_saved_token(self) -> None:
        owner_id = UUID(int=1)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        session.add_track(
            title="Starlight",
            artist="Muse",
            year=2006,
            spotify_uri="spotify:track:123",
        )

        repository = FakeSessionRepository(session)
        user_repository = FakeUserRepository(
            user=User.restore(
                id=owner_id,
                created_at=_TEST_TIME,
                name="Mathis",
                spotify=SpotifyAccount.connected_with(is_premium=True),
            )
        )
        metadata_generator = _MetadataGeneratorStub()
        spotify_playlist_creator = _SpotifyPlaylistCreatorStub()
        token_service = _TokenServiceStub()

        exporter = SpotifyExport(
            sessions=scoped(SessionRepository, repository),
            users=scoped(UserRepository, user_repository),
            metadata_generator=scoped(PlaylistMetadataGenerator, metadata_generator),
            spotify_playlist_creator=spotify_playlist_creator,
            get_spotify_access_token=scoped(GetSpotifyAccessToken, token_service),
        )

        exported = asyncio.run(exporter.export(session_id=session.id, user_id=owner_id))

        assert exported.id == "playlist-new"
        assert exported.track_count == 1
        assert session.playlist is not None
        assert session.playlist.spotify_playlist_id == "playlist-new"
        assert len(repository.saved_sessions) == 1
        assert metadata_generator.received_tracks is not None
        assert len(metadata_generator.received_tracks) == 1
        assert spotify_playlist_creator.created_calls == [
            (
                "token-123",
                "prompster · Roadtrip Mix",
                "Night drive through city lights",
            )
        ]
        assert spotify_playlist_creator.replaced_calls == [
            ("token-123", "playlist-new", ["spotify:track:123"])
        ]

    def test_export_updates_existing_playlist_without_resave(self) -> None:
        owner_id = UUID(int=2)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        track = session.add_track(
            title="Starlight",
            artist="Muse",
            year=2006,
            spotify_uri="spotify:track:123",
        )
        assert track.spotify_uri == "spotify:track:123"
        assert session.playlist is not None
        session.playlist.spotify_playlist_id = "playlist-existing"

        repository = FakeSessionRepository(session)
        user_repository = FakeUserRepository(
            user=User.restore(
                id=owner_id,
                created_at=_TEST_TIME,
                name="Mathis",
                spotify=SpotifyAccount.connected_with(is_premium=True),
            )
        )
        spotify_playlist_creator = _SpotifyPlaylistCreatorStub()

        exporter = SpotifyExport(
            sessions=scoped(SessionRepository, repository),
            users=scoped(UserRepository, user_repository),
            metadata_generator=scoped(
                PlaylistMetadataGenerator, _MetadataGeneratorStub()
            ),
            spotify_playlist_creator=spotify_playlist_creator,
            get_spotify_access_token=scoped(GetSpotifyAccessToken, _TokenServiceStub()),
        )

        exported = asyncio.run(exporter.export(session_id=session.id, user_id=owner_id))

        assert exported.id == "playlist-existing"
        assert repository.saved_sessions == []
        assert spotify_playlist_creator.created_calls == []
        assert spotify_playlist_creator.updated_calls == [
            (
                "token-123",
                "playlist-existing",
                "prompster · Roadtrip Mix",
                "Night drive through city lights",
            )
        ]
        assert spotify_playlist_creator.replaced_calls == [
            ("token-123", "playlist-existing", ["spotify:track:123"])
        ]

    def test_export_maps_token_failures_to_spotify_connection_error(self) -> None:
        owner_id = UUID(int=3)
        session = Session.create(title="Roadtrip", owner_id=owner_id)
        session.add_track(
            title="Starlight",
            artist="Muse",
            year=2006,
            spotify_uri="spotify:track:123",
        )

        exporter = SpotifyExport(
            sessions=scoped(SessionRepository, FakeSessionRepository(session)),
            users=scoped(
                UserRepository,
                FakeUserRepository(
                    user=User.restore(
                        id=owner_id,
                        created_at=_TEST_TIME,
                        name="Mathis",
                        spotify=SpotifyAccount.connected_with(is_premium=True),
                    )
                ),
            ),
            metadata_generator=scoped(
                PlaylistMetadataGenerator, _MetadataGeneratorStub()
            ),
            spotify_playlist_creator=_SpotifyPlaylistCreatorStub(),
            get_spotify_access_token=scoped(
                GetSpotifyAccessToken,
                _TokenServiceStub(error=SpotifyTokenRevokedError()),
            ),
        )

        with pytest.raises(
            SpotifyConnectionRequiredError,
            match="no connected Spotify account",
        ):
            asyncio.run(exporter.export(session_id=session.id, user_id=owner_id))

        exporter_with_missing_connection = SpotifyExport(
            sessions=scoped(SessionRepository, FakeSessionRepository(session)),
            users=scoped(
                UserRepository,
                FakeUserRepository(
                    user=User.restore(
                        id=owner_id,
                        created_at=_TEST_TIME,
                        name="Mathis",
                        spotify=SpotifyAccount.connected_with(is_premium=True),
                    )
                ),
            ),
            metadata_generator=scoped(
                PlaylistMetadataGenerator, _MetadataGeneratorStub()
            ),
            spotify_playlist_creator=_SpotifyPlaylistCreatorStub(),
            get_spotify_access_token=scoped(
                GetSpotifyAccessToken,
                _TokenServiceStub(error=SpotifyConnectionNotFoundError()),
            ),
        )

        with pytest.raises(
            SpotifyConnectionRequiredError,
            match="no connected Spotify account",
        ):
            asyncio.run(
                exporter_with_missing_connection.export(
                    session_id=session.id,
                    user_id=owner_id,
                )
            )
