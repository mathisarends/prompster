import { Resource } from "../context.js";
import type * as M from "../models.js";
import type { HttpOptions } from "../runtime/http.js";

export class SpotifyApi extends Resource {
  /**
   * Connect
   *
   * HTTP GET /api/v1/auth/spotify/connect
   */
  connect(options?: HttpOptions): Promise<Response> {
    return Resource.context(this).http.get("/api/v1/auth/spotify/connect", {
      ...options,
      operation: "spotify.connect",
      responses: { "307": [] },
      redirect: "manual",
    });
  }

  /**
   * Disconnect
   *
   * HTTP DELETE /api/v1/auth/spotify
   */
  disconnect(options?: HttpOptions): Promise<void> {
    return Resource.context(this).http.delete("/api/v1/auth/spotify", {
      ...options,
      operation: "spotify.disconnect",
      responses: { "204": [] },
    });
  }

  /**
   * Get Access Token
   *
   * HTTP GET /api/v1/auth/spotify/token
   */
  getAccessToken(options?: HttpOptions): Promise<M.SpotifyAccessTokenResponse> {
    return Resource.context(this).http.get("/api/v1/auth/spotify/token", {
      ...options,
      operation: "spotify.get_access_token",
      responses: { "200": ["application/json"] },
    });
  }

  /**
   * Search
   *
   * HTTP GET /api/v1/spotify/search
   */
  search(
    input: { query: string; types?: M.SpotifySearchType[]; limit?: number },
    options?: HttpOptions,
  ): Promise<M.SpotifyUnifiedSearchResponse> {
    return Resource.context(this).http.get("/api/v1/spotify/search", {
      ...options,
      operation: "spotify.search",
      responses: { "200": ["application/json"] },
      query: { query: input.query, types: input.types, limit: input.limit },
    });
  }
}
