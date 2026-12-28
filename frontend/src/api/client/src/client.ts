import { makeContext, type ClientOptions } from "./context.ts";
import { AuthClient } from "./auth/client.ts";
import { ImageAttachmentsClient } from "./imageAttachments/client.ts";
import { LlmClient } from "./llm/client.ts";
import { SessionClient } from "./session/client.ts";
import { SpotifyClient } from "./spotify/client.ts";
import { SystemClient } from "./system/client.ts";
import { UsersClient } from "./users/client.ts";

export interface PrompsterClient extends AsyncDisposable {
  readonly auth: AuthClient;
  readonly imageAttachments: ImageAttachmentsClient;
  readonly llm: LlmClient;
  readonly session: SessionClient;
  readonly spotify: SpotifyClient;
  readonly system: SystemClient;
  readonly users: UsersClient;
  close(): Promise<void>;
}

export function createClient(config: ClientOptions): PrompsterClient {
  const ctx = makeContext(config, createClient);
  return {
    auth: new AuthClient(ctx),
    imageAttachments: new ImageAttachmentsClient(ctx),
    llm: new LlmClient(ctx),
    session: new SessionClient(ctx),
    spotify: new SpotifyClient(ctx),
    system: new SystemClient(ctx),
    users: new UsersClient(ctx),
    close: ctx.close,
    [Symbol.asyncDispose]: ctx.close,
  };
}
