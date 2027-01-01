import pytest

_REQUIRED = {
    "S3_ACCESS_KEY": "access",
    "S3_ENDPOINT_URL": "http://storage.test",
    "S3_SECRET_KEY": "storage-secret",
    "SPOTIFY_CLIENT_ID": "client",
    "SPOTIFY_CLIENT_SECRET": "client-secret",
    "SPOTIFY_REDIRECT_URI": "http://127.0.0.1:8000/callback",
    "SPOTIFY_TOKEN_ENCRYPTION_KEY": "encryption-key",
    "STORAGE_BUCKET_NAME": "prompster-test",
}


@pytest.fixture
def required_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in _REQUIRED.items():
        monkeypatch.setenv(name, value)
