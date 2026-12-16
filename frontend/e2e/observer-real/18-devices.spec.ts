/**
 * 18-devices.spec.ts
 *
 * The four main journeys on emulated phones, on a slow mobile network and a slow CPU,
 * against the real servers. This is a simulation: Chromium with each phone's screen size,
 * pixel ratio, touch and user agent. It is not Safari, not a physical phone and not a person.
 *
 * Per phone, one scripted user:
 *   1. observer: sign in with a new code, send a report, get a receipt;
 *   2. citizen, no sign-in: send a report, then check it at /status;
 *   3. citizen: check a rumour at /check (a seeded, approved answer);
 *   4. feature phone: send a report by USSD at /phone.
 * Each page is checked with axe (WCAG 2.1 A and AA) and for sideways scrolling.
 *
 * Set EG_DEVICE_OUT to a file path to save the timings as JSON.
 */
import { appendFileSync, readFileSync } from "node:fs";
import { devices, expect, test, type Page } from "@playwright/test";
import { choosePlace, fillReport, knownPhone, signInNewObserver, stepIs } from "./helpers";

const AXE = readFileSync(require.resolve("axe-core/axe.min.js"), "utf8");

/** Chrome DevTools' "Fast 3G" and "Slow 3G" profiles. */
const FAST_3G = { label: "Fast 3G (563 ms, 1.44 Mbps down)", offline: false, latency: 563, downloadThroughput: (1.44 * 1024 * 1024) / 8, uploadThroughput: (675 * 1024) / 8 };
const SLOW_3G = { label: "Slow 3G (2 s, 400 kbps down)", offline: false, latency: 2000, downloadThroughput: (400 * 1024) / 8, uploadThroughput: (400 * 1024) / 8 };

/** Four phones on a weak signal with a 4x slower CPU, then a budget Android on the worst signal with a 6x slower CPU. */
const RUNS = [
  { phone: "iPhone SE", network: FAST_3G, cpu: 4 },
  { phone: "iPhone 15", network: FAST_3G, cpu: 4 },
  { phone: "Pixel 7", network: FAST_3G, cpu: 4 },
  { phone: "Galaxy A55", network: FAST_3G, cpu: 4 },
  { phone: "Galaxy A55", network: SLOW_3G, cpu: 6 },
] as const;

type Violation = { id: string; impact: string | null; targets: string[] };

async function axe(page: Page): Promise<Violation[]> {
  await page.addScriptTag({ content: AXE });
  return page.evaluate(async () => {
    const result = await (window as unknown as { axe: { run: (context: unknown, options: unknown) => Promise<{ violations: Array<{ id: string; impact: string | null; nodes: Array<{ target: string[] }> }> }> } }).axe.run(
      document,
      { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] } },
    );
    return result.violations.map((v) => ({ id: v.id, impact: v.impact, targets: v.nodes.map((n) => n.target.join(" ")) }));
  });
}

async function fitsTheScreen(page: Page): Promise<boolean> {
  return page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1);
}

async function checkPage(page: Page, where: string) {
  expect(await axe(page), `axe on ${where}`).toEqual([]);
  expect(await fitsTheScreen(page), `no sideways scroll on ${where}`).toBe(true);
}

for (const run of RUNS) {
  const name = run.phone;
  // Playwright runs every phone in Chromium here; the iPhone profiles keep their Safari user agent and screen.
  const phone: Partial<(typeof devices)[string]> = { ...devices[name] };
  delete phone.defaultBrowserType;
  const { label: networkLabel, ...network } = run.network;

  test.describe(`${name}, ${networkLabel}`, () => {
    test.use({ ...phone, reducedMotion: "reduce" });

    test(`${name}: report, receipt, rumour check and USSD on ${networkLabel}, CPU ${run.cpu}x slower`, async ({ context, page }) => {
      const cdp = await context.newCDPSession(page);
      await cdp.send("Network.enable");
      await cdp.send("Network.emulateNetworkConditions", network);
      await cdp.send("Emulation.setCPUThrottlingRate", { rate: run.cpu });
      await knownPhone(context);

      const seconds: Record<string, number> = {};
      const timed = async (step: string, run: () => Promise<void>) => {
        const start = Date.now();
        await run();
        seconds[step] = Math.round((Date.now() - start) / 100) / 10;
      };

      // 1. Observer: sign in, report, receipt.
      let receipt = "";
      await timed("observer sign-in", async () => {
        await signInNewObserver(page);
      });
      await checkPage(page, "observer home");
      await timed("observer report to receipt", async () => {
        await fillReport(page);
        await checkPage(page, "report review");
        await page.getByTestId("o11-send").click();
        await page.waitForURL(/\/o\/reports\/[0-9a-f-]{36}\?just-sent=1/, { timeout: 60_000 });
        receipt = (await page.getByTestId("receipt-card-code").textContent())!.trim();
      });
      expect(receipt).toMatch(/^EG-[0-9A-Z]{4}-[0-9A-Z]{4}$/);
      await checkPage(page, "receipt");

      // 2. Citizen (no sign-in): send a report, then follow it from the receipt to /status.
      //    /status only finds citizen reports, with the secret kept on the phone that sent it.
      let citizenReceipt = "";
      await timed("citizen report to receipt", async () => {
        await page.evaluate(() => window.localStorage.setItem("eg.citizenIntroSeen", "1"));
        await page.goto("/o/new/what?as=citizen");
        await expect(page.getByTestId("o05")).toBeVisible();
        await page.locator('input[name="category"][value="queues_crowding"]').check({ force: true });
        await page.getByTestId("continue").click();
        await stepIs(page, "danger");
        await page.getByTestId("o06-answer-no").click();
        await stepIs(page, "where");
        await choosePlace(page);
        await page.getByTestId("continue").click();
        await stepIs(page, "when");
        await page.getByTestId("continue").click();
        await stepIs(page, "describe");
        await page.locator("textarea").fill("The queue has not moved for two hours and no officials are at the table.");
        await page.getByTestId("o09-source").getByRole("radio").first().check({ force: true });
        await page.getByTestId("continue").click();
        const nameKeep = page.getByTestId("o09-name-keep");
        if (await nameKeep.isVisible({ timeout: 1500 }).catch(() => false)) await nameKeep.click();
        await stepIs(page, "evidence");
        await page.getByTestId("continue").click();
        await stepIs(page, "check");
        await page.getByTestId("o11-send").click();
        await expect(page.getByTestId("c01-check")).toBeVisible({ timeout: 60_000 });
        citizenReceipt = ((await page.getByTestId("c01").textContent()) ?? "").match(/EG-[0-9A-Z]{4}-[0-9A-Z]{4}/)?.[0] ?? "";
      });
      expect(citizenReceipt).toMatch(/^EG-[0-9A-Z]{4}-[0-9A-Z]{4}$/);
      await checkPage(page, "citizen receipt");
      await timed("receipt status", async () => {
        await page.getByTestId("c01-check").click();
        await page.waitForURL(/\/status/);
        if (!(await page.getByTestId("p01-result").isVisible({ timeout: 5_000 }).catch(() => false))) {
          await page.getByTestId("p01-code").fill(citizenReceipt);
          await page.getByTestId("p01-check").click();
        }
        await expect(page.getByTestId("p01-result")).toContainText(citizenReceipt, { timeout: 30_000 });
        await expect(page.getByTestId("p01-journey")).toBeVisible();
      });
      await checkPage(page, "/status");

      // 3. Citizen: a rumour with an approved answer (seeded by seed_demo_day).
      await timed("rumour check", async () => {
        await page.goto("/check");
        await page.getByTestId("check-text").fill("Voting has been moved to Saturday in Kano");
        await page.getByTestId("check-submit").click();
        await expect(page.getByTestId("check-checked")).toBeVisible({ timeout: 30_000 });
      });
      await checkPage(page, "/check");

      // 4. Feature phone: a full USSD report on the on-screen phone.
      await timed("USSD report", async () => {
        await page.goto("/phone?start=ussd");
        await expect(page.getByTestId("phone-dial")).toHaveValue("*347*88#");
        const send = async (reply: string | null, expectText: string | RegExp) => {
          if (reply !== null) await page.getByTestId("phone-ussd-reply").fill(reply);
          await page.getByTestId("phone-call").click();
          await expect(page.getByTestId("phone-ussd-text")).toContainText(expectText, { timeout: 30_000 });
        };
        await send(null, "ElectraGuard");
        await send("1", "What happened?");
        await send("1", "danger");
        await send("2", "state");
        await send("1", "LGA");
        await send("1", "happened");
        await send("Ballot boxes arrived without official seals", "Send?");
        await page.getByTestId("phone-ussd-reply").fill("1");
        await page.getByTestId("phone-call").click();
        await expect(page.getByTestId("phone-ussd-end")).toContainText(/EG-[A-Z0-9]{4}-[A-Z0-9]{4}/, { timeout: 30_000 });
      });
      await checkPage(page, "/phone");

      const row = { phone: name, viewport: phone.viewport, network: networkLabel, cpu: `${run.cpu}x slower`, seconds };
      console.log(JSON.stringify(row));
      if (process.env.EG_DEVICE_OUT) appendFileSync(process.env.EG_DEVICE_OUT, `${JSON.stringify(row)}\n`);
    });
  });
}
