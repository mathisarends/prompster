import { msg } from "@lit/localize";
import { subscribe, type Subscription } from "@api/api";
import type { SessionId } from "@api/identifiers";
import type {
  SpotifyExportEvent,
  SpotifyExportRetryEvent,
  SpotifyPlaylistExportResponse,
} from "@api/client";
import { streamFailure } from "@shared/api/stream-failure";

type StreamSpotifyExportOptions = {
  signal?: AbortSignal;
  onRetry?: (retry: SpotifyExportRetryEvent) => void;
};

export const streamSpotifyExport = async (
  sessionId: SessionId,
  { signal, onRetry }: StreamSpotifyExportOptions = {},
): Promise<SpotifyPlaylistExportResponse> => {
  let result: SpotifyPlaylistExportResponse | undefined;
  let stream: Subscription<SpotifyExportEvent> | undefined;
  try {
    stream = await subscribe(signal, (socket) => socket.exportSpotify({ sessionId }, { signal }));
    for await (const event of stream.events) {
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
  } finally {
    await stream?.socket.close();
  }
  if (!result) {
    throw new Error(msg("Der Spotify-Export wurde ohne Ergebnis beendet."));
  }
  return result;
};
