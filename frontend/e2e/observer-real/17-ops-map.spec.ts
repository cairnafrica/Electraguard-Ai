/**
 * S-05 Operations room: the reports map shades states by the sum of their LGA rows, outlines
 * states with urgent reports, filters the table by state, and asks no outside server for anything.
 */
import { expect, test, type Page } from "@playwright/test";
import { newCoordinator, server, staffSignIn } from "./helpers";

async function tableTotals(page: Page) {
  const rows = page.getByTestId("s05-lga-table").locator("tbody tr");
  const n = await rows.count();
  let reports = 0;
  let urgent = 0;
  for (let i = 0; i < n; i += 1) {
    const cells = rows.nth(i).locator("td");
    // Columns: LGA (row header), Reports (bar + number), Urgent.
    const count = Number((await cells.nth(0).innerText()).replace(/\D+/g, ""));
    const u = Number((await cells.nth(1).innerText()).replace(/\D+/g, ""));
    reports += count;
    urgent += u;
  }
  return { rows: n, reports, urgent };
}

test("the map matches the table, filters by state and stays on our own server", async ({ page }) => {
  // Known reports for today in two Kano LGAs and one Lagos LGA.
  server("closed", "KN-01", "late_materials=3");
  server("closed", "KN-02", "queues=2");
  server("closed", "LA-01", "equipment_failure=4");

  const hosts = new Set<string>();
  page.on("request", (req) => hosts.add(new URL(req.url()).hostname));

  await page.setViewportSize({ width: 1280, height: 900 });
  await staffSignIn(page, newCoordinator("Halima Sule"));
  await page.goto("/s/ops");
  const map = page.getByTestId("s05-map");
  await expect(map.locator("svg[role=img]")).toBeVisible({ timeout: 30_000 });
  await expect(map.locator("svg[role=img]")).toHaveAttribute("aria-label", /Map of reports by state/);

  const all = await tableTotals(page);
  expect(all.rows).toBeGreaterThan(0);

  for (const state of ["KN", "LA"]) {
    await page.getByTestId("s05-map-state").selectOption(state);
    await expect(page.getByTestId("s05-map-caption")).toContainText(/Showing \d+ LGAs? in/);
    const own = await tableTotals(page);
    const area = page.getByTestId(`s05-map-area-${state}`);
    // The state's shade comes from the same rows the table lists for it.
    await expect(area).toHaveAttribute("data-count", String(own.reports));
    expect(own.reports).toBeGreaterThanOrEqual(state === "KN" ? 5 : 4);
    // Urgent outline only where the table has urgent reports.
    if (own.urgent > 0) await expect(area).toHaveAttribute("data-urgent", "true");
    else await expect(area).not.toHaveAttribute("data-urgent", /.*/);
    // The picked state is outlined.
    await expect(page.getByTestId(`s05-map-outline-${state}`)).toBeAttached();
  }

  // Clicking a shape picks that state too; "All states" brings every row back.
  await page.getByTestId("s05-map-all").click();
  await expect(page.getByTestId("s05-lga-table").locator("tbody tr")).toHaveCount(all.rows);
  await page.getByTestId("s05-map-area-KN").click({ force: true });
  await expect(page.getByTestId("s05-map-state")).toHaveValue("KN");
  await page.getByTestId("s05-map-all").click();
  await expect(page.getByTestId("s05-map-state")).toHaveValue("");

  // The legend lists "No reports", at least one range and "Has urgent reports".
  const legend = page.getByTestId("s05-map-legend").locator("li");
  expect(await legend.count()).toBeGreaterThanOrEqual(3);

  // Only our own server: the outlines are files in /maps on the same host.
  expect([...hosts].every((h) => h === "localhost" || h === "127.0.0.1")).toBe(true);
});
