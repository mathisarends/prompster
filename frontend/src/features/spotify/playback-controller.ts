import { msg, str } from "@lit/localize";
import type { ReactiveController, ReactiveControllerHost } from "lit";
import { api } from "@api/api";
import { loadSpotifySdk } from "./services/spotify-sdk";
import { errorMessage } from "@shared/events";

export class PlaybackController implements ReactiveController {
  uri: string | null = null;
  paused = true;
  position = 0;
  duration = 0;
  volume = 0.72;
  shuffle = false;
  repeatMode: 0 | 1 | 2 = 0;
  get useDeviceOrder() {
    return this.shuffle || this.repeatMode === 1;
  }
  error = "";
  busy = false;
  private player?: Spotify.Player;
  private deviceId?: string;
  private connecting?: Promise<void>;
  private disposed = false;
  private clock?: number;
  constructor(private host: ReactiveControllerHost) {
    host.addController(this);
  }
  hostConnected(): void {
    this.disposed = false;
  }
  hostDisconnected(): void {
    this.disposed = true;
    this.player?.disconnect();
    this.player = undefined;
    window.clearInterval(this.clock);
  }
  private async connect(): Promise<void> {
    if (this.deviceId && this.player) {
      return;
    }
    if (this.connecting) {
      return this.connecting;
    }
    this.connecting = (async () => {
      const sdk = await loadSpotifySdk();
      if (this.disposed) {
        throw new Error(msg("Player geschlossen"));
      }
      const player = new sdk.Player({
        name: "Prompster Web Player",
        volume: this.volume,
        getOAuthToken: (callback) => {
          void api.spotify
            .getAccessToken()
            .then((result) => callback(result.accessToken))
            .catch((error) => {
              this.error = errorMessage(error);
              this.host.requestUpdate();
            });
        },
      });
      this.player = player;
      player.addListener("player_state_changed", (state) => {
        if (!state) {
          return;
        }
        this.uri = state.track_window.current_track.uri;
        this.paused = state.paused;
        this.position = state.position;
        this.duration = state.duration;
        this.shuffle = state.shuffle;
        this.repeatMode = state.repeat_mode;
        this.host.requestUpdate();
      });
      player.addListener("not_ready", () => {
        this.deviceId = undefined;
        this.host.requestUpdate();
      });
      await new Promise<void>((resolve, reject) => {
        const timer = window.setTimeout(
          () => reject(new Error(msg("Spotify ist noch nicht bereit. Bitte erneut versuchen."))),
          15_000,
        );
        player.addListener("ready", ({ device_id }) => {
          window.clearTimeout(timer);
          this.deviceId = device_id;
          resolve();
        });
        for (const event of [
          "initialization_error",
          "authentication_error",
          "account_error",
          "playback_error",
        ] as const) {
          player.addListener(event, ({ message }) => {
            window.clearTimeout(timer);
            this.error = message;
            this.host.requestUpdate();
            reject(new Error(message));
          });
        }
        void player
          .connect()
          .then((connected) => {
            if (!connected) {
              window.clearTimeout(timer);
              reject(new Error(msg("Spotify konnte nicht verbunden werden.")));
            }
          })
          .catch(reject);
      });
      if (this.disposed) {
        return;
      }
      window.clearInterval(this.clock);
      this.clock = window.setInterval(() => {
        if (!this.paused) {
          this.position = Math.min(this.position + 1000, this.duration);
          this.host.requestUpdate();
        }
      }, 1000);
    })()
      .catch((error) => {
        this.player?.disconnect();
        this.player = undefined;
        this.deviceId = undefined;
        throw error;
      })
      .finally(() => {
        this.connecting = undefined;
      });
    return this.connecting;
  }
  async toggle(uri: string, remaining: string[] = []): Promise<void> {
    if (this.busy) {
      return;
    }
    this.busy = true;
    this.error = "";
    this.host.requestUpdate();
    try {
      await this.connect();
      if (this.disposed) {
        return;
      }
      if (this.uri === uri) {
        await this.player!.togglePlay();
        return;
      }
      await this.player!.activateElement();
      const { accessToken } = await api.spotify.getAccessToken();
      if (this.disposed) {
        return;
      }
      const response = await fetch(
        `https://api.spotify.com/v1/me/player/play?device_id=${encodeURIComponent(this.deviceId!)}`,
        {
          method: "PUT",
          headers: { Authorization: `Bearer ${accessToken}`, "Content-Type": "application/json" },
          body: JSON.stringify({ uris: [uri, ...remaining] }),
        },
      );
      if (!response.ok) {
        throw new Error(
          response.status === 403
            ? msg("Für die Wiedergabe im Browser ist Spotify Premium erforderlich.")
            : msg(str`Spotify-Wiedergabe fehlgeschlagen (${response.status}).`),
        );
      }
      if (this.uri !== uri) {
        this.position = 0;
        this.duration = 0;
        this.uri = uri;
      }
    } catch (error) {
      this.error = errorMessage(error);
    } finally {
      this.busy = false;
      this.host.requestUpdate();
    }
  }
  async changeMode(mode: "shuffle" | "repeat"): Promise<void> {
    if (!this.deviceId || !this.uri || this.busy) {
      return;
    }
    const nextShuffle = !this.shuffle;
    const nextRepeat = this.repeatMode === 2 ? 0 : this.repeatMode === 1 ? 2 : 1;
    const state =
      mode === "shuffle" ? String(nextShuffle) : ["off", "context", "track"][nextRepeat];
    const query = new URLSearchParams({ device_id: this.deviceId, state });
    this.busy = true;
    this.error = "";
    this.host.requestUpdate();
    try {
      const { accessToken } = await api.spotify.getAccessToken();
      if (this.disposed) {
        return;
      }
      const response = await fetch(`https://api.spotify.com/v1/me/player/${mode}?${query}`, {
        method: "PUT",
        headers: { Authorization: `Bearer ${accessToken}` },
      });
      if (!response.ok) {
        throw new Error(msg(str`Spotify-Wiedergabe fehlgeschlagen (${response.status}).`));
      }
      if (mode === "shuffle") {
        this.shuffle = nextShuffle;
      } else {
        this.repeatMode = nextRepeat;
      }
    } catch (error) {
      this.error = errorMessage(error);
    } finally {
      this.busy = false;
      this.host.requestUpdate();
    }
  }

  async skip(direction: -1 | 1): Promise<void> {
    this.error = "";
    try {
      await (direction === -1 ? this.player?.previousTrack() : this.player?.nextTrack());
    } catch (error) {
      this.error = errorMessage(error);
    }
    this.host.requestUpdate();
  }

  async seek(position: number): Promise<void> {
    try {
      await this.player?.seek(position);
      this.position = position;
    } catch (error) {
      this.error = errorMessage(error);
    }
    this.host.requestUpdate();
  }
  async setVolume(volume: number): Promise<void> {
    try {
      await this.player?.setVolume(volume);
      this.volume = volume;
    } catch (error) {
      this.error = errorMessage(error);
    }
    this.host.requestUpdate();
  }
}
