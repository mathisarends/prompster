import { Resource } from "../context.js";
import type * as M from "../models.js";
import type { HttpOptions } from "../runtime/http.js";

export class SystemApi extends Resource {
  /**
   * Health Check
   *
   * HTTP GET /health
   */
  healthCheck(options?: HttpOptions): Promise<M.HealthResponse> {
    return Resource.context(this).http.get("/health", {
      ...options,
      operation: "system.health_check",
      responses: { "200": ["application/json"] },
    });
  }

  /**
   * Readiness Check
   *
   * HTTP GET /readiness
   */
  readinessCheck(options?: HttpOptions): Promise<M.ReadinessResponse> {
    return Resource.context(this).http.get("/readiness", {
      ...options,
      operation: "system.readiness_check",
      responses: { "200": ["application/json"] },
    });
  }
}
