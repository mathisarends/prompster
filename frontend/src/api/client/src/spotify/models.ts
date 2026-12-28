export type SpotifyAccessTokenResponse = {
  accessToken: string;
  expiresIn: number;
  scope: string;
};

export type SpotifyArtistResponse = {
  followers?: number | null;
  genres: string[];
  id: string;
  imageUrl?: string | null;
  name: string;
  popularity?: number | null;
};

export type SpotifyConnectionNotFoundProblem = {
  code: "spotify_connection_not_found";
  detail?: string;
  instance?: string;
  status: 409;
  title: string;
  type: "https://api.prompster.dev/problems/spotify_connection_not_found";
  [key: string]: unknown;
};

export type SpotifyPlaylistResponse = {
  coverUrl?: string | null;
  id: string;
  name: string;
  owner?: string | null;
  totalTracks?: number | null;
};

export type SpotifySearchType = "track" | "playlist" | "artist";

export type SpotifyTokenRevokedProblem = {
  code: "spotify_token_revoked";
  detail?: string;
  instance?: string;
  status: 410;
  title: string;
  type: "https://api.prompster.dev/problems/spotify_token_revoked";
  [key: string]: unknown;
};

export type SpotifyTrackResponse = {
  album?: string | null;
  artist: string;
  coverUrl?: string | null;
  id: string;
  title: string;
  url?: string | null;
  year: number;
};

export type SpotifyUnifiedSearchResponse = {
  artists: SpotifyArtistResponse[];
  playlists: SpotifyPlaylistResponse[];
  tracks: SpotifyTrackResponse[];
};
