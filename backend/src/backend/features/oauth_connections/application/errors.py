class SpotifyConnectionNotFoundError(Exception):
    pass


class SpotifyRedirectHostMismatchError(ValueError):
    pass


class SpotifyTokenRevokedError(Exception):
    pass
