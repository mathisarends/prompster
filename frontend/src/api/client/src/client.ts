import { makeContext, type ClientOptions } from "./context.js";
import { AuthApi } from "./namespaces/auth.js";
import { ImageAttachmentsApi } from "./namespaces/imageAttachments.js";
import { LlmApi } from "./namespaces/llm.js";
import { SessionApi } from "./namespaces/session.js";
import { SpotifyApi } from "./namespaces/spotify.js";
import { SystemApi } from "./namespaces/system.js";
import { UsersApi } from "./namespaces/users.js";

export interface PrompsterClient extends AsyncDisposable {
  readonly auth: AuthApi;
  readonly imageAttachments: ImageAttachmentsApi;
  readonly llm: LlmApi;
  readonly session: SessionApi;
  readonly spotify: SpotifyApi;
  readonly system: SystemApi;
  readonly users: UsersApi;
  close(): Promise<void>;
}

export function createClient(config: ClientOptions): PrompsterClient {
  const ctx = makeContext(config, createClient);
  return {
    auth: new AuthApi(ctx),
    imageAttachments: new ImageAttachmentsApi(ctx),
    llm: new LlmApi(ctx),
    session: new SessionApi(ctx),
    spotify: new SpotifyApi(ctx),
    system: new SystemApi(ctx),
    users: new UsersApi(ctx),
    close: ctx.close,
    [Symbol.asyncDispose]: ctx.close,
  };
}
