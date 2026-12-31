# Übersetzungen

[Zurück zum Frontend](../frontend/README.md)

Deutsch ist die Quellsprache, Englisch die Übersetzung. Beide nutzen [Lit Localize im Runtime-Modus](https://lit.dev/docs/localization/runtime-mode/) und wechseln ohne Neuladen.

## Text hinzufügen

Den deutschen Text in `msg(...)` direkt in die Ansicht schreiben, danach in `frontend/`:

```sh
npm run i18n:extract   # msg-Aufrufe -> locales/en.xlf; bestehende Übersetzungen bleiben erhalten
# Alle neuen <target>-Texte in locales/en.xlf übersetzen; <x>-Platzhalter beibehalten.
npm run i18n:build     # XLIFF -> src/shared/i18n/generated/en.ts + locale-codes.ts
npm run i18n:check     # Vollständigkeit, Platzhalter und Abweichungen der generierten Dateien
```

XLIFF und generierte Module gemeinsam einchecken, generierte Dateien nicht von Hand bearbeiten. Die CI lehnt fehlende, leere, veraltete oder ungültige Übersetzungen ab.

- `msg()` beim Rendern oder in einer Funktion aufrufen, nicht einmalig auf Modulebene. `@localized()` aktualisiert die Komponente beim Wechsel.
- Dynamische Texte als `` msg(str`… ${value} …`) `` schreiben und ganze Sätze übersetzen, damit Platzhalter ihren Platz wechseln können.
- Mehrzahlformen und wiederverwendete Texte gehören in `src/shared/i18n/messages.ts`.
- Nutzertexte, Songtitel und Texte des Backends bleiben unverändert. Die UI-Sprache ändert weder bestehende Chats noch das PDF.

## Sprache hinzufügen

1. `targetLocales` in `lit-localize.json` ergänzen.
2. Die Sprachauswahl in den Einstellungen und `speechLocale()` erweitern.
3. Das neue XLIFF übersetzen und bei Bedarf weitere `Intl.PluralRules`-Kategorien ergänzen.

## Welche Sprache gilt

Es gilt die gespeicherte Auswahl (`prompster.locale`), sonst die erste unterstützte Browsersprache, sonst Deutsch. Ohne Local Storage funktioniert das Umschalten weiter. Lässt sich ein Sprachmodul beim Start nicht laden, startet die App auf Deutsch.
