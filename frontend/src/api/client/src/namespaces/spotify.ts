import { Resource } from "../context.js";
import { operations } from "../problems.js";
import type * as M from "../models.js";
import type { HttpOptions } from "../runtime/http.js";

export class SpotifyApi extends Resource {
  /**
   * Connect
   *
   * HTTP GET /api/v1/auth/spotify/connect
   */
  readonly connect = Object.assign((
    options?: HttpOptions,
  ): Promise<Response> => {
    return Resource.context(this).http.get("/api/v1/auth/spotify/connect", {
      ...options,
      operation: "spotify.connect",
      responses: { "307": [] },
      redirect: "manual",
    });
  }, { problemFrom: operations.SpotifyConnectProblem });

  /**
   * Disconnect
   *
   * HTTP DELETE /api/v1/auth/spotify
   */
  readonly disconnect = Object.assign((
    options?: HttpOptions,
  ): Promise<void> => {
    return Resource.context(this).http.delete("/api/v1/auth/spotify", {
      ...options,
      operation: "spotify.disconnect",
      responses: { "204": [] },
    });
  }, { problemFrom: operations.SpotifyDisconnectProblem });

  /**
   * Get Access Token
   *
   * HTTP GET /api/v1/auth/spotify/token
   */
  readonly getAccessToken = Object.assign((
    options?: HttpOptions,
  ): Promise<M.SpotifyAccessTokenResponse> => {
    return Resource.context(this).http.get("/api/v1/auth/spotify/token", {
      ...options,
      operation: "spotify.get_access_token",
      responses: { "200": ["application/json"] },
    });
  }, { problemFrom: operations.SpotifyGetAccessTokenProblem });

  /**
   * Search
   *
   * HTTP GET /api/v1/spotify/search
   */
  readonly search = Object.assign((
    input: { query: string; types?: M.SpotifySearchType[]; limit?: number },
    options?: HttpOptions,
  ): Promise<M.SpotifyUnifiedSearchResponse> => {
    return Resource.context(this).http.get("/api/v1/spotify/search", {
      ...options,
      operation: "spotify.search",
      responses: { "200": ["application/json"] },
      query: { query: input.query, types: input.types, limit: input.limit },
    });
  }, { problemFrom: operations.SpotifySearchProblem });
}
