import { msg } from "@lit/localize";
import type { SpotifyExportRetryEvent, SpotifyPlaylistExportResponse } from "@/api/session-rpc";
import { openSessionStream, streamFailure } from "@/shared/api/session-rpc";

type StreamSpotifyExportOptions = {
  signal?: AbortSignal;
  onRetry?: (retry: SpotifyExportRetryEvent) => void;
};

export const streamSpotifyExport = async (
  sessionId: string,
  { signal, onRetry }: StreamSpotifyExportOptions = {},
): Promise<SpotifyPlaylistExportResponse> => {
  let result: SpotifyPlaylistExportResponse | undefined;
  try {
    await using events = await openSessionStream((session) =>
      session.exportSpotify({ sessionId }, { signal }),
    );
    for await (const event of events) {
      switch (event.type) {
        case "spotify_export.retry":
          onRetry?.(event);
          break;
        case "spotify_export.completed":
          result = event.playlist;
          break;
      }
    }
  } catch (error) {
    throw streamFailure(error, msg("Die Playlist konnte nicht zu Spotify exportiert werden."));
  }
  if (!result) {
    throw new Error(msg("Der Spotify-Export wurde ohne Ergebnis beendet."));
  }
  return result;
};
