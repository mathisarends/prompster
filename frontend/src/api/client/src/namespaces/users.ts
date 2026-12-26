import { Resource } from "../context.js";
import type * as M from "../models.js";
import type { HttpOptions } from "../runtime/http.js";

export class UsersApi extends Resource {
  /**
   * Delete Me
   *
   * HTTP DELETE /api/v1/users/me
   */
  deleteMe(options?: HttpOptions): Promise<void> {
    return Resource.context(this).http.delete("/api/v1/users/me", {
      ...options,
      operation: "users.delete_me",
      responses: { "204": [] },
    });
  }

  /**
   * Get Delete Information
   *
   * HTTP GET /api/v1/users/me/delete-information
   */
  getDeleteInformation(
    options?: HttpOptions,
  ): Promise<M.UserDeleteInformationResponse> {
    return Resource.context(this).http.get(
      "/api/v1/users/me/delete-information",
      {
        ...options,
        operation: "users.get_delete_information",
        responses: { "200": ["application/json"] },
      },
    );
  }

  /**
   * Get Me
   *
   * HTTP GET /api/v1/users/me
   */
  getMe(options?: HttpOptions): Promise<M.UserMeResponse> {
    return Resource.context(this).http.get("/api/v1/users/me", {
      ...options,
      operation: "users.get_me",
      responses: { "200": ["application/json"] },
    });
  }
}
