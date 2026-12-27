import { Resource } from "../context.js";
import { operations } from "../problems.js";
import type { HttpOptions } from "../runtime/http.js";

export class AuthApi extends Resource {
  /**
   * Google Login
   *
   * HTTP GET /api/v1/auth/google/login
   */
  readonly googleLogin = Object.assign((
    options?: HttpOptions,
  ): Promise<Response> => {
    return Resource.context(this).http.get("/api/v1/auth/google/login", {
      ...options,
      operation: "auth.google_login",
      responses: { "307": [] },
      redirect: "manual",
    });
  }, { problemFrom: operations.AuthGoogleLoginProblem });

  /**
   * Logout
   *
   * HTTP POST /api/v1/auth/logout
   */
  readonly logout = Object.assign((options?: HttpOptions): Promise<void> => {
    return Resource.context(this).http.post("/api/v1/auth/logout", {
      ...options,
      operation: "auth.logout",
      responses: { "204": [] },
    });
  }, { problemFrom: operations.AuthLogoutProblem });

  /**
   * Refresh
   *
   * HTTP POST /api/v1/auth/refresh
   */
  readonly refresh = Object.assign((options?: HttpOptions): Promise<void> => {
    return Resource.context(this).http.post("/api/v1/auth/refresh", {
      ...options,
      operation: "auth.refresh",
      responses: { "204": [] },
    });
  }, { problemFrom: operations.AuthRefreshProblem });

  /**
   * Spotify Login
   *
   * HTTP GET /api/v1/auth/spotify/login
   */
  readonly spotifyLogin = Object.assign((
    options?: HttpOptions,
  ): Promise<Response> => {
    return Resource.context(this).http.get("/api/v1/auth/spotify/login", {
      ...options,
      operation: "auth.spotify_login",
      responses: { "307": [] },
      redirect: "manual",
    });
  }, { problemFrom: operations.AuthSpotifyLoginProblem });
}
