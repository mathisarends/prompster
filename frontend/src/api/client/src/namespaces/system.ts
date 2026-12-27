import { Resource } from "../context.js";
import { operations } from "../problems.js";
import type * as M from "../models.js";
import type { HttpOptions } from "../runtime/http.js";

export class SystemApi extends Resource {
  /**
   * Health Check
   *
   * HTTP GET /health
   */
  readonly healthCheck = Object.assign((
    options?: HttpOptions,
  ): Promise<M.HealthResponse> => {
    return Resource.context(this).http.get("/health", {
      ...options,
      operation: "system.health_check",
      responses: { "200": ["application/json"] },
    });
  }, { problemFrom: operations.SystemHealthCheckProblem });

  /**
   * Readiness Check
   *
   * HTTP GET /readiness
   */
  readonly readinessCheck = Object.assign((
    options?: HttpOptions,
  ): Promise<M.ReadinessResponse> => {
    return Resource.context(this).http.get("/readiness", {
      ...options,
      operation: "system.readiness_check",
      responses: { "200": ["application/json"] },
    });
  }, { problemFrom: operations.SystemReadinessCheckProblem });
}
