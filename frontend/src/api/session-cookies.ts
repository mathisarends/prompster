import { ApiError, InterruptedStreamError, type RequestOptions } from "@api/client";

const renewalTimeoutMs = 30_000;

export class RenewalError extends ApiError {
  constructor(
    readonly renewal: "rejected" | "failed",
    status: number,
    code: string,
  ) {
    super({ status, code, title: "Session renewal failed" }, undefined);
  }
}

function waitFor<T>(work: Promise<T>, signal?: AbortSignal | null): Promise<T> {
  if (!signal) {
    return work;
  }
  signal.throwIfAborted();
  return new Promise<T>((resolve, reject) => {
    const abort = () => {
      if (signal.reason instanceof DOMException && signal.reason.name === "TimeoutError") {
        reject(
          new ApiError(
            { code: "request_timeout", status: 408, title: "Request timed out" },
            undefined,
          ),
        );
      } else {
        reject(signal.reason);
      }
    };
    signal.addEventListener("abort", abort, { once: true });
    work.then(resolve, reject).finally(() => signal.removeEventListener("abort", abort));
  });
}

export class SessionCookies {
  private generation = 0;
  private renewal?: Promise<void>;
  private readonly refresh: (options: RequestOptions) => Promise<void>;

  constructor(refresh: (options: RequestOptions) => Promise<void>) {
    this.refresh = refresh;
  }

  readonly fetch: typeof fetch = async (input, init) => {
    const signal = init?.signal;
    const generation = await this.ready(signal);
    const response = await fetch(input, init);
    if (response.status !== 401) {
      return response;
    }
    await response.body?.cancel();
    await this.renew(generation, signal);
    return fetch(input, init);
  };

  /** A retry is safe until connect() returns the session that can send RPCs. */
  connect<T>(open: (options: RequestOptions) => Promise<T>) {
    return async (options: RequestOptions = {}) => {
      const generation = await this.ready(options.signal);
      try {
        return await open(options);
      } catch (error) {
        if (!(error instanceof InterruptedStreamError)) {
          throw error;
        }
        await this.renew(generation, options.signal);
        return open(options);
      }
    };
  }

  private async ready(signal?: AbortSignal | null) {
    signal?.throwIfAborted();
    if (this.renewal) {
      await waitFor(this.renewal, signal);
    }
    return this.generation;
  }

  private async renew(generation: number, signal?: AbortSignal | null) {
    signal?.throwIfAborted();
    if (this.generation === generation) {
      this.renewal ??= this.renewCookie().finally(() => {
        this.renewal = undefined;
      });
      await waitFor(this.renewal, signal);
    }
  }

  private async renewCookie() {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), renewalTimeoutMs);
    try {
      const signal = controller.signal;
      await waitFor(this.refresh({ signal }), signal);
      this.generation++;
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        throw new RenewalError("rejected", 401, error.code);
      }
      if (controller.signal.aborted) {
        throw new RenewalError("failed", 504, "credentials_renewal_timeout");
      }
      throw new RenewalError("failed", 503, "credentials_renewal_failed");
    } finally {
      clearTimeout(timeout);
    }
  }
}
