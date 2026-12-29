import {
  cancellation,
  endpoint,
  type ClientConfig,
  type Params,
  type RequestOptions,
} from "./http.js";
import { Session } from "./session.js";
import {
  InterruptedStreamError,
  type DecodeError,
  type Problem,
} from "./values.js";

type Packet = Record<string, unknown>;

export class Connection {
  private readonly socket: WebSocket;
  private readonly queue: unknown[] = [];
  readonly signal: AbortSignal | undefined;
  private ended = false;
  private failure: unknown;
  private wake: (() => void) | undefined;

  private readonly abort = () => {
    this.finish(this.signal?.reason);
    this.socket.close();
  };

  private constructor(socket: WebSocket, signal?: AbortSignal) {
    this.socket = socket;
    this.signal = signal;
    signal?.addEventListener("abort", this.abort, { once: true });
    socket.addEventListener("message", (event) => {
      if (this.ended) return;
      if (this.queue.length >= 1024) {
        this.finish(new InterruptedStreamError("WebSocket queue full"));
        socket.close();
        return;
      }
      try {
        this.queue.push(JSON.parse(event.data as string));
        this.wake?.();
      } catch (error) {
        this.finish(error);
        socket.close();
      }
    });
    socket.addEventListener("error", () =>
      this.finish(new InterruptedStreamError("WebSocket failed")),
    );
    socket.addEventListener("close", (event) => {
      this.finish(
        event.code === 1000
          ? undefined
          : new InterruptedStreamError("WebSocket closed (" + event.code + ")"),
      );
    });
  }

  static async open(
    config: ClientConfig,
    path: string,
    params: Params,
    options: RequestOptions,
    protocol?: string,
    persistent = false,
  ): Promise<Connection> {
    const url = endpoint(config, path, params);
    const signal = cancellation(options);
    signal?.throwIfAborted();
    url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
    if (config.webSocketTicket) {
      const ticket = await config.webSocketTicket(new URL(url));
      url.searchParams.set("ticket", ticket);
    }
    signal?.throwIfAborted();
    const socket = protocol ? new WebSocket(url, protocol) : new WebSocket(url);
    const connection = new Connection(
      socket,
      persistent ? options.signal : signal,
    );
    const ready = new Promise<void>((resolve, reject) => {
      const cleanup = () => {
        socket.removeEventListener("open", opened);
        socket.removeEventListener("error", failed);
        socket.removeEventListener("close", failed);
        signal?.removeEventListener("abort", failed);
      };
      const opened = () => {
        cleanup();
        resolve();
      };
      const failed = () => {
        cleanup();
        connection.close();
        reject(
          signal?.reason ??
            new InterruptedStreamError("WebSocket connection failed"),
        );
      };
      socket.addEventListener("open", opened);
      socket.addEventListener("error", failed);
      socket.addEventListener("close", failed);
      signal?.addEventListener("abort", failed, { once: true });
    });
    await ready;
    return connection;
  }

  send(data: unknown): void {
    this.signal?.throwIfAborted();
    if (this.ended || this.socket.readyState !== WebSocket.OPEN) {
      throw new InterruptedStreamError("WebSocket is closed");
    }
    this.socket.send(JSON.stringify(data));
  }

  async next(): Promise<IteratorResult<unknown>> {
    if (this.wake) throw new Error("Concurrent reads on a WebSocket");
    if (!this.ended && !this.queue.length) {
      await new Promise<void>((resolve) => {
        this.wake = resolve;
      });
      this.wake = undefined;
    }
    if (this.queue.length) return { done: false, value: this.queue.shift() };
    if (this.failure !== undefined) throw this.failure;
    return { done: true, value: undefined };
  }

  [Symbol.asyncIterator](): AsyncIterator<unknown> {
    return this;
  }

  close(): void {
    this.finish();
    this.socket.close(1000);
  }

  private finish(error?: unknown): void {
    if (this.ended) return;
    this.ended = true;
    this.failure = error;
    this.signal?.removeEventListener("abort", this.abort);
    this.wake?.();
  }
}

export interface Channel<Input, Output> extends AsyncIterable<Output> {
  send(value: Input): void;
  close(): void;
}

export class Sockets {
  private readonly config: ClientConfig;
  private readonly error: DecodeError;
  constructor(config: ClientConfig, decodeError: DecodeError) {
    this.config = config;
    this.error = decodeError;
  }

  async connect(
    path: string,
    params: Params,
    options: RequestOptions,
  ): Promise<Session> {
    const connection = await Connection.open(
      this.config,
      path,
      params,
      options,
      undefined,
      true,
    );
    return new Session(connection, this.error);
  }

  async request<T>(
    path: string,
    method: string,
    params: Packet,
    options: RequestOptions,
    decode: (data: unknown) => T,
  ): Promise<T> {
    for await (const packet of this.exchange(path, method, params, options)) {
      if ("result" in packet) return decode(packet.result);
    }
    throw new InterruptedStreamError("Missing WebSocket result");
  }

  async *stream<T>(
    path: string,
    method: string,
    params: Packet,
    options: RequestOptions,
    decode: (data: unknown) => T,
  ): AsyncGenerator<T> {
    for await (const packet of this.exchange(path, method, params, options)) {
      if (packet.method === "$/event")
        yield decode((packet.params as Packet).data);
    }
  }

  async channel<Input, Output>(
    path: string,
    params: Params,
    options: RequestOptions,
    encode: (data: Input) => unknown,
    decode: (data: unknown) => Output,
  ): Promise<Channel<Input, Output>> {
    const connection = await Connection.open(
      this.config,
      path,
      params,
      options,
    );
    const error = this.error;
    return {
      send: (value) => connection.send(encode(value)),
      close: () => connection.close(),
      async *[Symbol.asyncIterator]() {
        try {
          for await (const packet of connection) {
            if (packet && typeof packet === "object" && "error" in packet)
              throw error(packet.error as Problem);
            yield decode(packet);
          }
        } finally {
          connection.close();
        }
      },
    };
  }

  private async *exchange(
    path: string,
    method: string,
    params: Packet,
    options: RequestOptions,
  ): AsyncGenerator<Packet> {
    const connection = await Connection.open(this.config, path, {}, options);
    try {
      connection.send({ jsonrpc: "2.0", id: 1, method, params });
      for await (const item of connection) {
        const packet = item as Packet;
        if (packet.error) {
          const error = packet.error as Problem;
          throw this.error((error.data as Problem | undefined) ?? error);
        }
        yield packet;
        if ("result" in packet) return;
      }
      throw new InterruptedStreamError("WebSocket closed before result");
    } finally {
      connection.close();
    }
  }
}
