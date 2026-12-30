type MaybePromise<T> = T | Promise<T>;

export interface TokenProvider {
  token(): MaybePromise<string>;
  refresh(): MaybePromise<string | void>;
}

export type TokenSource = string | (() => MaybePromise<string>) | TokenProvider;

export class BearerAuth {
  private readonly source: TokenSource;
  private renewal: Promise<void> | undefined;
  private version = 0;
  private replacement: string | undefined;

  constructor(source: TokenSource) {
    this.source = source;
  }

  async current(): Promise<readonly [token: string, generation: number]> {
    if (this.renewal) await this.renewal;
    const generation = this.version;
    const source = this.source;
    if (typeof source === "string") return [source, generation];
    const token =
      this.replacement ??
      (await (typeof source === "function" ? source() : source.token()));
    if (this.version !== generation || this.renewal) return this.current();
    return [token, generation];
  }

  async renew(generation: number): Promise<boolean> {
    const source = this.source;
    if (typeof source !== "object") return false;
    if (this.version !== generation) return true;
    if (!this.renewal) {
      this.renewal = Promise.resolve()
        .then(() => source.refresh())
        .then((token) => {
          this.replacement = token ?? undefined;
          this.version += 1;
        })
        .finally(() => {
          this.renewal = undefined;
        });
    }
    await this.renewal;
    return true;
  }
}
