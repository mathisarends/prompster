import { Resource } from "../context.js";
import { operations } from "../problems.js";
import type * as M from "../models.js";
import type { HttpOptions } from "../runtime/http.js";

export class UsersApi extends Resource {
  /**
   * Delete Me
   *
   * HTTP DELETE /api/v1/users/me
   */
  readonly deleteMe = Object.assign((options?: HttpOptions): Promise<void> => {
    return Resource.context(this).http.delete("/api/v1/users/me", {
      ...options,
      operation: "users.delete_me",
      responses: { "204": [] },
    });
  }, { problemFrom: operations.UsersDeleteMeProblem });

  /**
   * Get Delete Information
   *
   * HTTP GET /api/v1/users/me/delete-information
   */
  readonly getDeleteInformation = Object.assign((
    options?: HttpOptions,
  ): Promise<M.UserDeleteInformationResponse> => {
    return Resource.context(this).http.get(
      "/api/v1/users/me/delete-information",
      {
        ...options,
        operation: "users.get_delete_information",
        responses: { "200": ["application/json"] },
      },
    );
  }, { problemFrom: operations.UsersGetDeleteInformationProblem });

  /**
   * Get Me
   *
   * HTTP GET /api/v1/users/me
   */
  readonly getMe = Object.assign((
    options?: HttpOptions,
  ): Promise<M.UserMeResponse> => {
    return Resource.context(this).http.get("/api/v1/users/me", {
      ...options,
      operation: "users.get_me",
      responses: { "200": ["application/json"] },
    });
  }, { problemFrom: operations.UsersGetMeProblem });
}
