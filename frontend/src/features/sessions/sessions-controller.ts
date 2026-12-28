import { createMutationController, createQueryController } from "@tanstack/lit-query";
import type { ReactiveControllerHost } from "lit";
import { api } from "@api/api";
import type { SessionId } from "@api/client/src/session";
import { sessionListKey, sessionListQuery } from "@api/queries";
import { queryClient } from "@api/query-client";

/** API ownership and invalidation live outside the reusable sidebar. */
export class SessionsController {
  readonly list;
  readonly remove;
  readonly star;
  readonly unstar;
  readonly rename;
  constructor(host: ReactiveControllerHost) {
    this.list = createQueryController(host, sessionListQuery());
    this.remove = createMutationController(host, {
      mutationFn: (sessionId: SessionId) => api.session.delete({ sessionId }),
    });
    this.star = createMutationController(host, {
      mutationFn: (sessionId: SessionId) => api.session.star({ sessionId }),
    });
    this.unstar = createMutationController(host, {
      mutationFn: (sessionId: SessionId) => api.session.unstar({ sessionId }),
    });
    this.rename = createMutationController(host, {
      mutationFn: ({ sessionId, title }: { sessionId: SessionId; title: string }) =>
        api.session.update({ sessionId, body: { title } }),
    });
  }
  get busy(): boolean {
    return (
      this.remove().isPending ||
      this.star().isPending ||
      this.unstar().isPending ||
      this.rename().isPending
    );
  }
  refresh(): Promise<void> {
    return queryClient.invalidateQueries({ queryKey: sessionListKey });
  }
}
