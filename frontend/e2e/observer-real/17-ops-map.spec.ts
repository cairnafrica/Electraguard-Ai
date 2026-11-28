/**
 * S-05 Operations room: the reviewed reports map shows the server's reviewed counts by state, never
 * an exact number under 5, matches its own table, works from the keyboard, and asks no outside
 * server for anything. Oyo, Rivers and Sokoto are used because no other spec seeds them.
 */
import { expect, test } from "@playwright/test";
import { newCoordinator, server, staffSignIn } from "./helpers";

type Cell = { count: number | null; suppressed: boolean };
type Reviewed = { total: Cell; states: Array<{ state_code: string; state_name: string } & Cell>; no_area: Cell };

test("the map shows reviewed reports by state with small numbers hidden", async ({ page }) => {
  // Today's reviewed reports: 7 in Oyo, 3 in Sokoto and 2 in Rivers. Sokoto and Rivers hide each
  // other (3 + 2 = 5), so the total cannot reveal either one.
  server("closed", "OY-01", "late_materials=4", "queues=3");
  server("closed", "SO-01", "equipment_failure=3");
  server("closed", "RI-01", "queues=2");

  const hosts = new Set<string>();
  page.on("request", (req) => hosts.add(new URL(req.url()).hostname));

  await page.setViewportSize({ width: 1280, height: 900 });
  await staffSignIn(page, newCoordinator("Halima Sule"));
  const overview = page.waitForResponse((res) => res.url().includes("/api/v1/ops/overview") && res.status() === 200);
  await page.goto("/s/ops");
  const reviewed = ((await (await overview).json()) as { reviewed_by_state: Reviewed }).reviewed_by_state;

  // The server never sends an exact count under 5.
  for (const cell of [reviewed.total, reviewed.no_area, ...reviewed.states]) {
    if (cell.suppressed) expect(cell.count).toBeNull();
    else expect(cell.count === 0 || (cell.count ?? 0) >= 5).toBe(true);
  }
  const byCode = new Map(reviewed.states.map((s) => [s.state_code, s]));
  expect(byCode.get("OY")).toMatchObject({ count: 7, suppressed: false });
  expect(byCode.get("SO")).toMatchObject({ count: null, suppressed: true });
  expect(byCode.get("RI")).toMatchObject({ count: null, suppressed: true });

  const map = page.getByTestId("s05-map");
  await expect(map.getByTestId("s05-map-svg")).toBeVisible({ timeout: 30_000 });
  await expect(map.getByTestId("s05-map-svg")).toHaveAttribute("aria-label", /Map of reviewed reports by state/);

  // Map shapes and table rows say the same thing.
  await expect(page.getByTestId("s05-map-area-OY")).toHaveAttribute("data-count", "7");
  await expect(page.getByTestId("s05-map-row-OY")).toContainText("7");
  for (const code of ["SO", "RI"]) {
    await expect(page.getByTestId(`s05-map-area-${code}`)).toHaveAttribute("data-count", "hidden");
    await expect(page.getByTestId(`s05-map-row-${code}`)).toHaveText(/Hidden for privacy/);
  }
  // A state with no reviewed reports today is plain.
  await expect(page.getByTestId("s05-map-area-FC")).toHaveAttribute("data-count", "0");
  await expect(map).not.toContainText(/\b[1-4] reviewed reports?\b/);

  // Clicking a shape outlines it and says its number.
  await page.getByTestId("s05-map-area-OY").click({ force: true });
  await expect(page.getByTestId("s05-map-caption")).toHaveText("Oyo: 7 reviewed reports");
  await expect(page.getByTestId("s05-map-outline-OY")).toBeAttached();
  await page.getByTestId("s05-map-clear").click();
  await expect(page.getByTestId("s05-map-outline-OY")).toHaveCount(0);

  // The table is the keyboard way in: Enter on a row picks that state on the map.
  const soRow = page.getByTestId("s05-map-table").locator("tbody tr", { has: page.getByTestId("s05-map-row-SO") });
  await soRow.focus();
  await expect(page.getByTestId("s05-map-outline-SO")).toBeAttached();
  await soRow.press("Enter");
  await expect(page.getByTestId("s05-map-caption")).toHaveText("Sokoto: hidden for privacy");
  await expect(page.getByTestId("s05-map-counts-note")).toBeVisible();
  await expect(page.getByTestId("s05-map-kbd-hint")).toBeVisible();

  // The legend has "None", "Fewer than 5" and at least one range of shown counts.
  expect(await page.getByTestId("s05-map-legend").locator("li").count()).toBeGreaterThanOrEqual(3);

  // On a phone the map and table stack without sideways scrolling.
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(map.getByTestId("s05-map-svg")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);

  // Only our own server: the outlines are a file in /maps on the same host.
  expect([...hosts].every((h) => h === "localhost" || h === "127.0.0.1")).toBe(true);
});
