import type { ReactiveController, ReactiveControllerHost } from "lit";
import { api } from "@api/api";
import type {
  PlaylistTrackId,
  SessionId,
  SpotifyPlaylistExportResponse,
  UserCurationEventId,
} from "@api/client/src/session";
import type { SpotifyTrackResponse } from "@api/client/src/spotify";
import { streamSpotifyExport } from "./api/spotify-export-stream";
import { emit, errorMessage } from "@shared/events";

type Host = ReactiveControllerHost & HTMLElement & { sessionId: SessionId | "" };

export class DeckController implements ReactiveController {
  pending = "";
  error = "";
  retry: { attempt: number; maxAttempts: number } | null = null;
  pdfUrl = "";
  exported?: SpotifyPlaylistExportResponse;
  private abort = new AbortController();
  private revision = 0;
  constructor(private host: Host) {
    host.addController(this);
  }
  hostDisconnected(): void {
    this.reset();
  }
  reset(): void {
    this.revision++;
    this.abort.abort();
    this.abort = new AbortController();
    if (this.pdfUrl) {
      URL.revokeObjectURL(this.pdfUrl);
    }
    this.pdfUrl = "";
    this.exported = undefined;
    this.pending = "";
    this.error = "";
    this.retry = null;
  }
  private async run(
    name: string,
    action: (sessionId: SessionId, signal: AbortSignal) => Promise<void>,
  ): Promise<void> {
    const { sessionId } = this.host;
    if (this.pending || !sessionId) {
      return;
    }
    const revision = this.revision;
    this.pending = name;
    this.error = "";
    this.host.requestUpdate();
    try {
      await action(sessionId, this.abort.signal);
    } catch (error) {
      if (revision === this.revision) {
        this.error = errorMessage(error);
      }
    } finally {
      if (revision === this.revision) {
        this.pending = "";
        this.host.requestUpdate();
      }
    }
  }
  add(track: SpotifyTrackResponse): Promise<void> {
    return this.run("add", async (sessionId, signal) => {
      await api.session.addTrack(
        {
          sessionId,
          body: {
            title: track.title,
            artist: track.artist,
            year: track.year,
            spotifyUri: `spotify:track:${track.id}`,
            coverUrl: track.coverUrl,
          },
        },
        { signal },
      );
      signal.throwIfAborted();
      emit(this.host, "deck-changed");
    });
  }
  remove(trackId: PlaylistTrackId): Promise<void> {
    return this.run(trackId, async (sessionId, signal) => {
      await api.session.removeTrack({ sessionId, trackId }, { signal });
      signal.throwIfAborted();
      emit(this.host, "deck-changed");
    });
  }
  restore(eventId: UserCurationEventId): Promise<void> {
    return this.run(eventId, async (sessionId, signal) => {
      await api.session.restoreCurationEvent({ sessionId, eventId }, { signal });
      signal.throwIfAborted();
      emit(this.host, "deck-changed");
    });
  }
  pdf(preview: boolean): Promise<void> {
    return this.run("pdf", async (sessionId, signal) => {
      const blob = await api.session.exportPdf(
        { sessionId, pages: preview ? 1 : undefined },
        { signal },
      );
      signal.throwIfAborted();
      const url = URL.createObjectURL(blob);
      if (preview) {
        if (this.pdfUrl) {
          URL.revokeObjectURL(this.pdfUrl);
        }
        this.pdfUrl = url;
        return;
      }
      const link = document.createElement("a");
      link.href = url;
      link.download = `prompster-${sessionId}.pdf`;
      document.body.append(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    });
  }
  spotify(): Promise<void> {
    return this.run("spotify", async (sessionId, signal) => {
      this.retry = null;
      const playlist = await streamSpotifyExport(sessionId, {
        signal,
        onRetry: (event) => {
          this.retry = { attempt: event.attempt, maxAttempts: event.maxAttempts };
          this.host.requestUpdate();
        },
      });
      signal.throwIfAborted();
      this.exported = playlist;
    });
  }
}
