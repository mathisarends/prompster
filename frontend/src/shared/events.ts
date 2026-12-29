import { msg } from "@lit/localize";
import { isSignedOut } from "@api/api";
import { RenewalError } from "@api/session-cookies";

export function emit<T>(target: EventTarget, type: string, detail?: T): boolean {
  return target.dispatchEvent(new CustomEvent(type, { detail, bubbles: true, composed: true }));
}
/** A failed session renewal is explained here: its own message is technical and in English. */
export function errorMessage(error: unknown): string {
  if (isSignedOut(error)) {
    return msg("Deine Sitzung ist abgelaufen. Lade die Seite neu, um dich wieder anzumelden.");
  }
  if (error instanceof RenewalError && error.renewal === "failed") {
    return msg("Die Verbindung zum Server ist gerade nicht verfügbar.");
  }
  return error instanceof Error
    ? error.message
    : msg("Etwas ist schiefgelaufen. Bitte versuche es erneut.");
}
