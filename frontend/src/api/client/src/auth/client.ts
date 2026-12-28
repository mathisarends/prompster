import { Resource } from "../context.ts";
import type { HttpOptions } from "../transport/http.ts";
import { withRefreshErrors } from "./errors.ts";

export class AuthClient extends Resource {
  /**
   * Google Login
   *
   * HTTP GET /api/v1/auth/google/login
   */
  readonly googleLogin = (options?: HttpOptions): Promise<Response> => {
    return Resource.context(this).http.get("/api/v1/auth/google/login", {
      ...options,
      operation: "auth.google_login",
      responses: { "307": [] },
      redirect: "manual",
    });
  };

  /**
   * Logout
   *
   * HTTP POST /api/v1/auth/logout
   */
  readonly logout = (options?: HttpOptions): Promise<void> => {
    return Resource.context(this).http.post("/api/v1/auth/logout", {
      ...options,
      operation: "auth.logout",
      responses: { "204": [] },
    });
  };

  /**
   * Refresh
   *
   * HTTP POST /api/v1/auth/refresh
   */
  readonly refresh = withRefreshErrors((
    options?: HttpOptions,
  ): Promise<void> => {
    return Resource.context(this).http.post("/api/v1/auth/refresh", {
      ...options,
      operation: "auth.refresh",
      responses: { "204": [] },
    });
  });

  /**
   * Spotify Login
   *
   * HTTP GET /api/v1/auth/spotify/login
   */
  readonly spotifyLogin = (options?: HttpOptions): Promise<Response> => {
    return Resource.context(this).http.get("/api/v1/auth/spotify/login", {
      ...options,
      operation: "auth.spotify_login",
      responses: { "307": [] },
      redirect: "manual",
    });
  };
}
