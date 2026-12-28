import { Resource } from "../context.ts";
import type { HttpOptions } from "../transport/http.ts";
import type { LlmOptionsResponse } from "./models.ts";

export class LlmClient extends Resource {
  /**
   * List Options
   *
   * HTTP GET /api/v1/llm-options
   */
  readonly listOptions = (
    options?: HttpOptions,
  ): Promise<LlmOptionsResponse> => {
    return Resource.context(this).http.get("/api/v1/llm-options", {
      ...options,
      operation: "llm.list_options",
      responses: { "200": ["application/json"] },
    });
  };
}
