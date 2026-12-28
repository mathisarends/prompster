import { Resource } from "../context.ts";
import type { HttpOptions } from "../transport/http.ts";
import type {
  UserDeleteInformationResponse,
  UserMeResponse,
} from "./models.ts";
import {
  withDeleteMeErrors,
  withGetDeleteInformationErrors,
  withGetMeErrors,
} from "./errors.ts";

export class UsersClient extends Resource {
  /**
   * Delete Me
   *
   * HTTP DELETE /api/v1/users/me
   */
  readonly deleteMe = withDeleteMeErrors((
    options?: HttpOptions,
  ): Promise<void> => {
    return Resource.context(this).http.delete("/api/v1/users/me", {
      ...options,
      operation: "users.delete_me",
      responses: { "204": [] },
    });
  });

  /**
   * Get Delete Information
   *
   * HTTP GET /api/v1/users/me/delete-information
   */
  readonly getDeleteInformation = withGetDeleteInformationErrors((
    options?: HttpOptions,
  ): Promise<UserDeleteInformationResponse> => {
    return Resource.context(this).http.get(
      "/api/v1/users/me/delete-information",
      {
        ...options,
        operation: "users.get_delete_information",
        responses: { "200": ["application/json"] },
      },
    );
  });

  /**
   * Get Me
   *
   * HTTP GET /api/v1/users/me
   */
  readonly getMe = withGetMeErrors((
    options?: HttpOptions,
  ): Promise<UserMeResponse> => {
    return Resource.context(this).http.get("/api/v1/users/me", {
      ...options,
      operation: "users.get_me",
      responses: { "200": ["application/json"] },
    });
  });
}
