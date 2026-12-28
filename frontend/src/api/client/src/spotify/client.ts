import { Resource } from "../context.ts";
import type { HttpOptions } from "../transport/http.ts";
import type {
  SpotifyAccessTokenResponse,
  SpotifySearchType,
  SpotifyUnifiedSearchResponse,
} from "./models.ts";
import {
  withConnectErrors,
  withDisconnectErrors,
  withGetAccessTokenErrors,
  withSearchErrors,
} from "./errors.ts";

export class SpotifyClient extends Resource {
  /**
   * Connect
   *
   * HTTP GET /api/v1/auth/spotify/connect
   */
  readonly connect = withConnectErrors((
    options?: HttpOptions,
  ): Promise<Response> => {
    return Resource.context(this).http.get("/api/v1/auth/spotify/connect", {
      ...options,
      operation: "spotify.connect",
      responses: { "307": [] },
      redirect: "manual",
    });
  });

  /**
   * Disconnect
   *
   * HTTP DELETE /api/v1/auth/spotify
   */
  readonly disconnect = withDisconnectErrors((
    options?: HttpOptions,
  ): Promise<void> => {
    return Resource.context(this).http.delete("/api/v1/auth/spotify", {
      ...options,
      operation: "spotify.disconnect",
      responses: { "204": [] },
    });
  });

  /**
   * Get Access Token
   *
   * HTTP GET /api/v1/auth/spotify/token
   */
  readonly getAccessToken = withGetAccessTokenErrors((
    options?: HttpOptions,
  ): Promise<SpotifyAccessTokenResponse> => {
    return Resource.context(this).http.get("/api/v1/auth/spotify/token", {
      ...options,
      operation: "spotify.get_access_token",
      responses: { "200": ["application/json"] },
    });
  });

  /**
   * Search
   *
   * HTTP GET /api/v1/spotify/search
   */
  readonly search = withSearchErrors((
    input: { query: string; types?: SpotifySearchType[]; limit?: number },
    options?: HttpOptions,
  ): Promise<SpotifyUnifiedSearchResponse> => {
    return Resource.context(this).http.get("/api/v1/spotify/search", {
      ...options,
      operation: "spotify.search",
      responses: { "200": ["application/json"] },
      query: { query: input.query, types: input.types, limit: input.limit },
    });
  });
}
