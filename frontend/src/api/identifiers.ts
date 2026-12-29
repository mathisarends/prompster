declare const brand: unique symbol;

export type SessionId = string & { readonly [brand]: "SessionId" };

export function parseSessionId(value: string | undefined): SessionId | null {
  return value && /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(value)
    ? (value as SessionId)
    : null;
}
