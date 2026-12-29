export type Shape =
  | string
  | null
  | {
      fields: ReadonlyArray<
        readonly [
          wire: string,
          local: string,
          value: Shape,
          discriminator?: unknown,
        ]
      >;
    }
  | { items: Shape }
  | { values: Shape }
  | { variants: readonly Shape[] };

export interface Problem {
  code?: string;
  status?: number;
  title?: string;
  message?: string;
  data?: unknown;
}

export class ApiError<T = unknown> extends Error {
  readonly code: string;
  readonly status: number;
  readonly data: T;

  constructor(problem: Problem, data: T) {
    super(problem.title ?? problem.message ?? "Request failed");
    this.name = new.target.name;
    this.code = problem.code ?? "unknown_error";
    this.status = problem.status ?? 500;
    this.data = data;
  }
}

export class InterruptedStreamError extends Error {}

export type DecodeError = (problem: Problem) => ApiError;

export class Codec {
  private readonly models: Readonly<Record<string, Shape>>;

  constructor(models: Readonly<Record<string, Shape>>) {
    this.models = models;
  }

  encode(value: unknown, shape: Shape): unknown {
    return this.map(value, shape, true);
  }

  decode<T>(value: unknown, shape: Shape): T {
    return this.map(value, shape, false) as T;
  }

  private map(value: unknown, shape: Shape, writing: boolean): unknown {
    if (value === null || typeof value !== "object" || shape === null)
      return value;
    if (typeof shape === "string") {
      return this.map(value, this.models[shape] ?? null, writing);
    }
    if ("variants" in shape) {
      for (const variant of shape.variants) {
        const mapped = this.map(value, variant, writing);
        if (mapped !== value) return mapped;
      }
      return value;
    }
    if ("items" in shape) {
      return Array.isArray(value)
        ? value.map((item) => this.map(item, shape.items, writing))
        : value;
    }
    if (Array.isArray(value)) return value;
    if ("values" in shape) {
      return Object.fromEntries(
        Object.entries(value).map(([k, v]) => [
          k,
          this.map(v, shape.values, writing),
        ]),
      );
    }
    const result = new Map<string, unknown>(Object.entries(value));
    let matched = false;
    for (const [wire, local, field, discriminator] of shape.fields) {
      const key = writing ? local : wire;
      if (!Object.hasOwn(value, key)) continue;
      matched = true;
      const item = (value as Record<string, unknown>)[key];
      if (discriminator !== undefined && item !== discriminator) return value;
      result.delete(key);
      result.set(writing ? wire : local, this.map(item, field, writing));
    }
    return matched ? Object.fromEntries(result) : value;
  }
}
