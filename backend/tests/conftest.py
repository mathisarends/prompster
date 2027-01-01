import pytest

_REQUIRED = {
    "SPOTIFY_CLIENT_ID": "client",
    "SPOTIFY_CLIENT_SECRET": "client-secret",
    "SPOTIFY_REDIRECT_URI": "http://127.0.0.1:8000/callback",
    "STORAGE_BUCKET_NAME": "prompster-test",
}


@pytest.fixture
def required_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in _REQUIRED.items():
        monkeypatch.setenv(name, value)
