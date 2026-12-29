import pytest


@pytest.fixture
def runtime_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_URI", "sqlite+aiosqlite://")
    monkeypatch.setenv("REDIS_URL", "redis://redis.test/0")
    monkeypatch.setenv("JWT_SECRET", "test-signing-key-with-at-least-32-bytes")
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "client")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "google-test-secret")
    monkeypatch.setenv("GOOGLE_REDIRECT_URI", "http://127.0.0.1:8000/callback")
    monkeypatch.setenv("SPOTIFY_CLIENT_ID", "client")
    monkeypatch.setenv("SPOTIFY_CLIENT_SECRET", "spotify-test-secret")
    monkeypatch.setenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8000/callback")
    monkeypatch.setenv("S3_ENDPOINT_URL", "http://storage.test")
    monkeypatch.setenv("S3_ACCESS_KEY", "access")
    monkeypatch.setenv("S3_SECRET_KEY", "storage-test-secret")
    monkeypatch.setenv("STORAGE_BUCKET_NAME", "test")
