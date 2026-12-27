import { test, expect } from "@playwright/test";
import { deckId, mockApi, session, song } from "./fixtures";

function collection() {
  const data = session();
  data.playlist.tracks.push(
    { ...song, id: "two", title: "Test II", year: 1991, spotifyUri: "spotify:track:two" },
    { ...song, id: "three", title: "Test III", year: 2000, spotifyUri: "spotify:track:three" },
    { ...song, id: "four", title: "Test IV", year: 2016, spotifyUri: "spotify:track:four" },
  );
  return data;
}

test("composer has the same surface before, during and after focus", async ({ page }) => {
  await mockApi(page);
  await page.goto("/new");
  const input = page.getByRole("textbox", { name: "Nachricht", exact: true });
  await expect(page.locator("studio-page music-card")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Sprachmodus" })).toHaveCount(0);
  const form = page.locator("chat-composer form");
  const surface = () =>
    form.evaluate((node) => {
      const css = getComputedStyle(node);
      return [css.backgroundColor, css.borderColor, css.boxShadow, css.outline, node.clientHeight];
    });
  const initial = await surface();
  expect(initial.slice(0, 2)).toEqual(["rgb(14, 14, 14)", "rgb(26, 26, 26)"]);
  await input.hover();
  expect(await surface()).toEqual(initial);
  await input.fill("Roadtrip");
  await expect(input).toBeFocused();
  expect(await surface()).toEqual(initial);
  await input.blur();
  expect(await surface()).toEqual(initial);
});

for (const premium of [false, true]) {
  test(`composer and ${premium ? "Premium" : "external"} player keep a centered transport and aligned bottom edge`, async ({
    page,
  }) => {
    await mockApi(page, true, false, collection());
    if (premium) {
      await page.route("**/api/v1/users/me", (route) =>
        route.fulfill({
          json: { id: "user", name: "Mathi", spotifyConnected: true, spotifyPremium: true },
        }),
      );
    }
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto(`/chat/${deckId}`);
    const composer = page.locator("chat-composer form");
    const player = page.locator("player-bar");
    await expect(player).toBeVisible();
    await expect(composer).toBeVisible();
    async function checkAlignment() {
      const field = (await composer.boundingBox())!;
      const bar = (await player.boundingBox())!;
      expect(bar.y + bar.height).toBeCloseTo(field.y + field.height, 0);
      const play = (await player.locator(".play").boundingBox())!;
      const deck = (await page.locator("deck-panel").boundingBox())!;
      expect(play.x + play.width / 2).toBeCloseTo(bar.x + bar.width / 2, 0);
      expect(bar.x - deck.x).toBeCloseTo(25, 0);
      expect(deck.x + deck.width - bar.x - bar.width).toBeCloseTo(24, 0);
      if (premium) {
        const progress = (await player.locator(".progress").boundingBox())!;
        expect(progress.x + progress.width / 2).toBeCloseTo(bar.x + bar.width / 2, 0);
        await expect(player.getByRole("slider", { name: "Lautstärke" })).toBeVisible();
      } else {
        await expect(player.getByRole("link")).toHaveAccessibleName("Song auf Spotify anhören");
        const provider = (await player.locator(".provider").boundingBox())!;
        expect(provider.x).toBeGreaterThan(play.x + play.width);
        expect(provider.y + provider.height / 2).toBeCloseTo(bar.y + bar.height / 2, 0);
      }
      expect(bar.x).toBeGreaterThan(field.x + field.width);
      expect(bar.x + bar.width).toBeLessThan(page.viewportSize()!.width);
      expect(await player.evaluate((node) => node.scrollWidth <= node.clientWidth)).toBe(true);
      return bar.height;
    }
    const initial = await checkAlignment();
    expect(initial).toBe((await composer.boundingBox())!.height);
    await page.getByRole("tab", { name: "Karten" }).click();
    await page
      .getByRole("textbox", { name: "Nachricht", exact: true })
      .fill("Eins\nZwei\nDrei\nVier");
    const multiline = await checkAlignment();
    expect(multiline).toBe(initial);
    await page.locator("chat-page #images").setInputFiles({
      name: "cover.png",
      mimeType: "image/png",
      buffer: Buffer.from("fixture"),
    });
    await expect(page.getByRole("button", { name: "cover.png entfernen" })).toBeVisible();
    expect(await checkAlignment()).toBe(initial);
    const list = page.locator("deck-panel .body");
    await list.evaluate((node) => node.scrollTo(0, node.scrollHeight));
    const last = (await page.locator("deck-panel music-card").last().boundingBox())!;
    expect(last.y + last.height).toBeLessThanOrEqual((await player.boundingBox())!.y);
    await page.setViewportSize({ width: 1040, height: 740 });
    await checkAlignment();
    await page.setViewportSize({ width: 320, height: 690 });
    await expect(composer).toBeHidden();
    const mobile = (await player.boundingBox())!;
    const mobilePlay = (await player.locator(".play").boundingBox())!;
    expect(mobile.height).toBeLessThan(initial);
    expect(mobilePlay.x + mobilePlay.width / 2).toBeCloseTo(160, 0);
    expect(await player.evaluate((node) => node.scrollWidth <= node.clientWidth)).toBe(true);
  });
}

test("mobile cards flip independently and the player respects hidden answers", async ({ page }) => {
  await mockApi(page, true, false, collection());
  await page.goto(`/chat/${deckId}`);
  const panel = page.locator("deck-panel");
  await expect(panel).toBeVisible();
  await page.setViewportSize({ width: 360, height: 720 });
  await expect(page.locator("side-bar")).toHaveCount(0);
  await page.getByRole("tab", { name: "Karten" }).click();
  for (const medium of ["lp", "mc", "cd", "stream"]) {
    await expect(panel.locator(`music-card .${medium}`)).toBeVisible();
  }
  await page.getByRole("checkbox", { name: "Auflösung verbergen" }).check();
  await expect(panel.getByRole("img", { name: "Spotify-QR-Code" })).toHaveCount(4);
  await expect(panel.locator("music-card article").first()).toHaveText("");
  await expect(panel.locator("player-bar")).not.toContainText("Dancing Queen");
  await expect(panel.locator("player-bar track-cover")).toHaveCount(0);
  const reveal = page.getByRole("button", { name: "Karte 1 aufdecken" });
  await reveal.press("Enter");
  await expect(panel.locator("player-bar")).toContainText("Dancing Queen");
  await expect(panel.getByRole("img", { name: "Spotify-QR-Code" })).toHaveCount(3);
  await page.getByRole("button", { name: "Nächster Song" }).click();
  await expect(panel.locator("player-bar")).not.toContainText("Test II");
  await expect(panel.locator("player-bar a.play")).toHaveAttribute(
    "href",
    "https://open.spotify.com/track/two",
  );
  await page.getByRole("tab", { name: "Playlist" }).click();
  await page.getByRole("button", { name: "Test III auswählen" }).click();
  await expect(panel.locator("player-bar a.play")).toHaveAttribute(
    "href",
    "https://open.spotify.com/track/three",
  );
  await page.getByRole("button", { name: "Songs hinzufügen" }).click();
  await expect(page.getByRole("searchbox", { name: "Songs suchen" })).toBeFocused();
  expect(await panel.evaluate((node) => node.scrollWidth <= node.clientWidth)).toBe(true);
});

test("Premium transport starts the playlist from the selected track and supports mute", async ({
  page,
}) => {
  await mockApi(page, true, false, collection());
  await page.route("**/api/v1/users/me", (route) =>
    route.fulfill({
      json: {
        id: "user",
        name: "Mathi",
        spotifyConnected: true,
        spotifyPremium: true,
      },
    }),
  );
  await page.route("**/api/v1/auth/spotify/token", (route) =>
    route.fulfill({ json: { accessToken: "fixture" } }),
  );
  const plays: string[][] = [];
  await page.route("https://api.spotify.com/v1/me/player/play?*", (route) => {
    plays.push(route.request().postDataJSON().uris);
    return route.fulfill({ status: 204 });
  });
  await page.addInitScript(() => {
    Object.assign(window, {
      Spotify: {
        Player: class {
          ready?: (device: { device_id: string }) => void;
          addListener(name: string, callback: typeof this.ready) {
            if (name === "ready") {
              this.ready = callback;
            }
          }
          async connect() {
            this.ready?.({ device_id: "local" });
            return true;
          }
          async activateElement() {}
          async setVolume() {}
          disconnect() {}
        },
      },
    });
  });
  await page.setViewportSize({ width: 390, height: 770 });
  await page.goto(`/chat/${deckId}`);
  await page.getByRole("button", { name: "Deck öffnen" }).click();
  await page.getByRole("button", { name: "Test II abspielen" }).click();
  await expect
    .poll(() => plays)
    .toEqual([["spotify:track:two", "spotify:track:three", "spotify:track:four"]]);
  await expect(page.getByRole("slider", { name: "Wiedergabeposition" })).toBeVisible();
  await page.getByRole("button", { name: "Stummschalten" }).click();
  await expect(page.getByRole("slider", { name: "Lautstärke" })).toHaveValue("0");
  await page.getByRole("button", { name: "Ton einschalten" }).click();
  await expect(page.getByRole("slider", { name: "Lautstärke" })).toHaveValue("0.72");
  await page.getByRole("button", { name: "Nächster Song" }).click();
  await expect.poll(() => plays.at(-1)).toEqual(["spotify:track:three", "spotify:track:four"]);
  await page.setViewportSize({ width: 1440, height: 840 });
  const modes: string[] = [];
  await page.route(/api\.spotify\.com\/v1\/me\/player\/(repeat|shuffle)\?/, (route) => {
    const url = new URL(route.request().url());
    expect(url.searchParams.get("device_id")).toBe("local");
    modes.push(url.pathname.split("/").at(-1) + ":" + url.searchParams.get("state"));
    return route.fulfill({ status: 204 });
  });
  const shuffle = page.getByRole("button", { name: "Zufallswiedergabe" });
  await shuffle.click();
  await expect(shuffle).toHaveAttribute("aria-pressed", "true");
  await shuffle.click();
  await page.getByRole("button", { name: "Wiederholen", exact: true }).click();
  await page.getByRole("button", { name: "Wiederholen", exact: true }).click();
  await page.getByRole("button", { name: "Titel wiederholen" }).click();
  await expect
    .poll(() => modes)
    .toEqual(["shuffle:true", "shuffle:false", "repeat:context", "repeat:track", "repeat:off"]);
});
