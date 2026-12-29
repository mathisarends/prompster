import { BearerAuth, type TokenSource } from "./auth.js";
import {
  InterruptedStreamError,
  type DecodeError,
  type Problem,
} from "./values.js";

export interface ClientConfig {
  baseUrl: string;
  auth?: BearerAuth | TokenSource;
  credentials?: RequestCredentials;
  fetch?: typeof globalThis.fetch;
  webSocketTicket?: (url: URL) => string | Promise<string>;
}

export interface RequestOptions {
  headers?: HeadersInit;
  timeoutMs?: number;
  idempotencyKey?: string;
  signal?: AbortSignal;
}

type Fields = Readonly<Record<string, unknown>>;

export interface Params {
  path?: Fields;
  query?: Fields;
  headers?: Fields;
  body?: unknown;
  files?: Readonly<Record<string, Blob | undefined>>;
}

export function endpoint(
  config: ClientConfig,
  path: string,
  params: Params,
): URL {
  for (const [key, value] of Object.entries(params.path ?? {})) {
    path = path.replaceAll("{" + key + "}", encodeURIComponent(String(value)));
  }
  const url = new URL(config.baseUrl.replace(/\/+$/, "") + path);
  for (const [key, value] of Object.entries(params.query ?? {})) {
    for (const item of Array.isArray(value) ? value : [value]) {
      if (item !== undefined)
        url.searchParams.append(key, item === null ? "" : String(item));
    }
  }
  return url;
}

export function cancellation(options: RequestOptions): AbortSignal | undefined {
  if (options.timeoutMs === undefined) return options.signal;
  const timeout = AbortSignal.timeout(options.timeoutMs);
  return options.signal ? AbortSignal.any([options.signal, timeout]) : timeout;
}

export class Http {
  private readonly config: ClientConfig;
  private readonly auth: BearerAuth | undefined;
  private readonly decodeError: DecodeError;
  constructor(config: ClientConfig, decodeError: DecodeError) {
    this.config = config;
    this.decodeError = decodeError;
    this.auth =
      config.auth === undefined || config.auth instanceof BearerAuth
        ? config.auth
        : new BearerAuth(config.auth);
  }

  async request<T>(
    verb: string,
    path: string,
    params: Params,
    options: RequestOptions,
    decode: (data: unknown) => T,
    binary = false,
  ): Promise<T> {
    const response = await this.send(verb, path, params, options);
    if (binary) return decode(await response.blob());
    const body = await response.text();
    return decode(body ? JSON.parse(body) : undefined);
  }

  async *events<T>(
    path: string,
    params: Params,
    options: RequestOptions,
    decode: (data: unknown) => T,
  ): AsyncGenerator<T> {
    const response = await this.send("GET", path, params, options);
    if (!response.body) throw new InterruptedStreamError("No response stream");
    const reader = response.body
      .pipeThrough(new TextDecoderStream())
      .getReader();
    let buffer = "";
    try {
      while (true) {
        const next = await reader.read();
        if (next.done) break;
        buffer += next.value;
        const frames = buffer.split(/\r?\n\r?\n/);
        buffer = frames.pop() ?? "";
        for (const frame of frames) {
          const lines = frame.split(/\r?\n/);
          const kind = lines
            .find((line) => line.startsWith("event:"))
            ?.slice(6)
            .trim();
          if (kind === "end") return;
          const values = lines
            .filter((line) => line.startsWith("data:"))
            .map((line) => line.slice(5).trimStart());
          if (!values.length) continue;
          const payload: unknown = JSON.parse(values.join("\n"));
          if (kind === "error") throw this.decodeError(payload as Problem);
          yield decode(payload);
        }
      }
      throw new InterruptedStreamError(
        "Stream closed without a terminal event",
      );
    } finally {
      await reader.cancel().catch(() => undefined);
      reader.releaseLock();
    }
  }

  private async send(
    verb: string,
    path: string,
    params: Params,
    options: RequestOptions,
  ): Promise<Response> {
    const url = endpoint(this.config, path, params);
    const headers = new Headers(options.headers);
    for (const [key, value] of Object.entries(params.headers ?? {})) {
      if (value !== undefined) headers.set(key, String(value));
    }
    if (options.idempotencyKey !== undefined)
      headers.set("Idempotency-Key", options.idempotencyKey);
    const init: RequestInit = {
      method: verb,
      headers,
      signal: cancellation(options) ?? null,
    };
    if (this.config.credentials !== undefined)
      init.credentials = this.config.credentials;
    if (params.files) {
      const form = new FormData();
      for (const [key, file] of Object.entries(params.files)) {
        if (file !== undefined) form.append(key, file);
      }
      init.body = form;
    } else if (params.body !== undefined) {
      if (!headers.has("Content-Type"))
        headers.set("Content-Type", "application/json");
      init.body = JSON.stringify(params.body);
    }
    const fetch = this.config.fetch ?? globalThis.fetch;
    for (let attempt = 0; ; attempt++) {
      init.signal?.throwIfAborted();
      const auth = this.auth;
      const credentials = await auth?.current();
      if (credentials) headers.set("Authorization", "Bearer " + credentials[0]);
      const response = await fetch(url, init);
      if (response.ok) return response;
      const status = response.status;
      const text = await response.text();
      if (
        attempt === 0 &&
        status === 401 &&
        (verb === "GET" || verb === "HEAD") &&
        auth &&
        credentials &&
        (await auth.renew(credentials[1]))
      )
        continue;
      let problem: Problem;
      try {
        problem = JSON.parse(text) as Problem;
      } catch {
        problem = { title: response.statusText };
      }
      throw this.decodeError({ ...problem, status });
    }
  }
}
