import pytest
from pydantic import ValidationError

from backend.features.oauth_connections.application import (
    SpotifyRedirectHostMismatchError,
)
from backend.features.oauth_connections.infrastructure.settings import (
    SpotifyAuthSettings,
)

_CONFIGURED = {
    "client_id": "client-id",
    "client_secret": "client-secret",
    "redirect_uri": "http://127.0.0.1:8000/callback",
    "token_encryption_key": "encryption-key",
}


@pytest.mark.parametrize("name", _CONFIGURED)
def test_rejects_a_blank_required_value(name: str) -> None:
    with pytest.raises(ValidationError, match=name):
        SpotifyAuthSettings(_env_file=None, **{**_CONFIGURED, name: " "})


def test_requires_the_callback_on_the_host_of_the_frontend() -> None:
    settings = SpotifyAuthSettings(_env_file=None, **_CONFIGURED)

    settings.validate_redirect_host("http://127.0.0.1:5173")
    with pytest.raises(SpotifyRedirectHostMismatchError):
        settings.validate_redirect_host("http://localhost:5173")
