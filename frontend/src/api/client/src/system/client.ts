import { Resource } from "../context.ts";
import type { HttpOptions } from "../transport/http.ts";
import type { HealthResponse, ReadinessResponse } from "./models.ts";
import { withReadinessCheckErrors } from "./errors.ts";

export class SystemClient extends Resource {
  /**
   * Health Check
   *
   * HTTP GET /health
   */
  readonly healthCheck = (options?: HttpOptions): Promise<HealthResponse> => {
    return Resource.context(this).http.get("/health", {
      ...options,
      operation: "system.health_check",
      responses: { "200": ["application/json"] },
    });
  };

  /**
   * Readiness Check
   *
   * HTTP GET /readiness
   */
  readonly readinessCheck = withReadinessCheckErrors((
    options?: HttpOptions,
  ): Promise<ReadinessResponse> => {
    return Resource.context(this).http.get("/readiness", {
      ...options,
      operation: "system.readiness_check",
      responses: { "200": ["application/json"] },
    });
  });
}
