import { Resource } from "../context.js";
import { operations } from "../problems.js";
import type * as M from "../models.js";
import type { HttpOptions } from "../runtime/http.js";

export class LlmApi extends Resource {
  /**
   * List Options
   *
   * HTTP GET /api/v1/llm-options
   */
  readonly listOptions = Object.assign((
    options?: HttpOptions,
  ): Promise<M.LlmOptionsResponse> => {
    return Resource.context(this).http.get("/api/v1/llm-options", {
      ...options,
      operation: "llm.list_options",
      responses: { "200": ["application/json"] },
    });
  }, { problemFrom: operations.LlmListOptionsProblem });
}
