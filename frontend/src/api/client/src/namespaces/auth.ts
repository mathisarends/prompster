import { Resource } from "../context.js";
import type { HttpOptions } from "../runtime/http.js";

export class AuthApi extends Resource {
  /**
   * Google Login
   *
   * HTTP GET /api/v1/auth/google/login
   */
  googleLogin(options?: HttpOptions): Promise<Response> {
    return Resource.context(this).http.get("/api/v1/auth/google/login", {
      ...options,
      operation: "auth.google_login",
      responses: { "307": [] },
      redirect: "manual",
    });
  }

  /**
   * Logout
   *
   * HTTP POST /api/v1/auth/logout
   */
  logout(options?: HttpOptions): Promise<void> {
    return Resource.context(this).http.post("/api/v1/auth/logout", {
      ...options,
      operation: "auth.logout",
      responses: { "204": [] },
    });
  }

  /**
   * Refresh
   *
   * HTTP POST /api/v1/auth/refresh
   */
  refresh(options?: HttpOptions): Promise<void> {
    return Resource.context(this).http.post("/api/v1/auth/refresh", {
      ...options,
      operation: "auth.refresh",
      responses: { "204": [] },
    });
  }

  /**
   * Spotify Login
   *
   * HTTP GET /api/v1/auth/spotify/login
   */
  spotifyLogin(options?: HttpOptions): Promise<Response> {
    return Resource.context(this).http.get("/api/v1/auth/spotify/login", {
      ...options,
      operation: "auth.spotify_login",
      responses: { "307": [] },
      redirect: "manual",
    });
  }
}
