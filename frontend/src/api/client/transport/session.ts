import { cancellation, type RequestOptions } from "./http.js";
import type { Connection } from "./sockets.js";
import {
  InterruptedStreamError,
  type DecodeError,
  type Problem,
} from "./values.js";

type Packet = Record<string, unknown>;

export interface MessageStream<T>
  extends AsyncIterableIterator<T>, AsyncDisposable {
  close(): void;
}

class Pending {
  private readonly queue: Packet[] = [];
  private wake: (() => void) | undefined;
  private failure: unknown;
  private ended = false;
  private readonly abort = () => this.cancel(this.signal?.reason);

  constructor(
    private readonly signal: AbortSignal | undefined,
    private readonly stop: () => void,
  ) {
    signal?.addEventListener("abort", this.abort, { once: true });
  }

  push(packet: Packet): void {
    if (this.queue.length >= 128) {
      this.cancel(new InterruptedStreamError("WebSocket stream queue full"));
      return;
    }
    this.queue.push(packet);
    this.wake?.();
  }

  finish(error?: unknown): void {
    this.ended = true;
    this.failure = error;
    this.signal?.removeEventListener("abort", this.abort);
    this.wake?.();
  }

  cancel(error?: unknown): void {
    this.queue.length = 0;
    if (!this.ended) this.stop();
    this.finish(error);
  }

  async next(): Promise<Packet | undefined> {
    if (this.wake) throw new Error("Concurrent reads on a WebSocket stream");
    if (!this.ended && !this.queue.length) {
      await new Promise<void>((resolve) => {
        this.wake = resolve;
      });
      this.wake = undefined;
    }
    const packet = this.queue.shift();
    if (packet) return packet;
    if (this.failure !== undefined) throw this.failure;
    return undefined;
  }
}

export class Session {
  private readonly pending = new Map<number, Pending>();
  private nextId = 1;
  private readonly reader: Promise<void>;
  private closed = false;

  constructor(
    private readonly connection: Connection,
    private readonly error: DecodeError,
  ) {
    this.reader = this.read();
  }

  async request<T>(
    method: string,
    params: Packet,
    options: RequestOptions,
    decode: (data: unknown) => T,
  ): Promise<T> {
    const operation = this.send(method, params, options);
    try {
      const response = await operation.next();
      if (!response || !("result" in response))
        throw new InterruptedStreamError("Missing WebSocket result");
      return decode(response.result);
    } finally {
      operation.cancel();
    }
  }

  async stream<T>(
    method: string,
    params: Packet,
    options: RequestOptions,
    decode: (data: unknown) => T,
  ): Promise<MessageStream<T>> {
    const operation = this.send(method, params, options);
    const opened = await operation.next();
    if (opened?.method !== "$/open") {
      operation.cancel();
      throw new InterruptedStreamError("Missing WebSocket stream confirmation");
    }
    const stream: MessageStream<T> = {
      [Symbol.asyncIterator]() {
        return this;
      },
      async next() {
        try {
          const packet = await operation.next();
          if (!packet || "result" in packet)
            return { done: true, value: undefined };
          return { done: false, value: decode((packet.params as Packet).data) };
        } catch (error) {
          operation.cancel();
          throw error;
        }
      },
      async return() {
        operation.cancel();
        return { done: true, value: undefined };
      },
      close: () => operation.cancel(),
      async [Symbol.asyncDispose]() {
        operation.cancel();
      },
    };
    return stream;
  }

  async close(): Promise<void> {
    this.finish(new InterruptedStreamError("WebSocket session closed"));
    await this.reader;
  }

  private send(
    method: string,
    params: Packet,
    options: RequestOptions,
  ): Pending {
    if (this.closed)
      throw new InterruptedStreamError("WebSocket session is closed");
    const signal = cancellation(options);
    signal?.throwIfAborted();
    const id = this.nextId++;
    this.connection.send({ jsonrpc: "2.0", id, method, params });
    const operation = new Pending(signal, () => {
      if (!this.pending.delete(id) || this.closed) return;
      try {
        this.connection.send({
          jsonrpc: "2.0",
          method: "$/cancel",
          params: { id },
        });
      } catch (error) {
        this.finish(error);
      }
    });
    this.pending.set(id, operation);
    return operation;
  }

  private async read(): Promise<void> {
    try {
      for await (const data of this.connection) {
        if (this.closed) return;
        const packet = data as Packet;
        const id = (
          "method" in packet ? (packet.params as Packet).id : packet.id
        ) as number;
        const operation = this.pending.get(id);
        if (!operation) continue;
        if (packet.error) {
          const error = packet.error as Problem;
          operation.finish(
            this.error((error.data as Problem | undefined) ?? error),
          );
        } else {
          operation.push(packet);
          if ("result" in packet) operation.finish();
        }
        if ("result" in packet || packet.error) this.pending.delete(id);
      }
      this.finish(new InterruptedStreamError("WebSocket disconnected"));
    } catch (error) {
      this.finish(error);
    }
  }

  private finish(error: unknown): void {
    if (this.closed) return;
    this.closed = true;
    for (const operation of this.pending.values()) operation.cancel(error);
    this.pending.clear();
    this.connection.close();
  }
}
