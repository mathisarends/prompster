from backend.features.oauth_connections.infrastructure.settings import (
    SpotifyAuthSettings,
)


def test_login_and_connection_flows_keep_their_state_in_separate_cookies() -> None:
    settings = SpotifyAuthSettings(
        client_id="client-id",
        client_secret="client-secret",
        redirect_uri="https://example.com/callback",
    )

    assert settings.login_state_cookie_name != settings.state_cookie_name
