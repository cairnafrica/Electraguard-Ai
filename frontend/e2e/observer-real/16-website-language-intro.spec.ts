/**
 * 16-website-language-intro.spec.ts
 *
 * The three onboarding and navigation problems found on 27 November, checked against the real servers:
 * - the observer app has a way back to the website;
 * - a language chosen in the app is the language of the website pages, including a page the browser
 *   kept from before the change (the reported bug: English page with a Hausa footer);
 * - a language already chosen on the website skips the app's language screen;
 * - a citizen sees one short intro before the first report, and only once.
 */
import { expect, test } from "@playwright/test";
import { knownPhone, signInNewObserver } from "./helpers";

const HAUSA_FOOTER = "Idan wani yana cikin haɗari, kira 112";
const ENGLISH_FOOTER = "If someone is in danger, call 112";

test("the app leads back to the website, and the website follows the app's language", async ({ context, page }) => {
  await knownPhone(context);
  await signInNewObserver(page);

  // The menu has the website, and following it lands on the public home.
  await page.getByTestId("menu").click();
  await page.getByTestId("menu-website").click();
  await page.waitForURL((url) => url.pathname === "/");
  await expect(page.getByRole("contentinfo").getByText(ENGLISH_FOOTER)).toBeVisible();

  // Switch the app to Hausa, then go Back to the page the browser already holds in English.
  await page.goto("/o");
  await page.getByTestId("menu").click();
  await page.getByTestId("menu-language").locator("select").selectOption("ha");
  await expect(page.locator("html")).toHaveAttribute("lang", /^ha/);
  await page.keyboard.press("Escape");
  // Closing the menu already stepped back out of its history entry, so one Back returns to the website.
  await page.goBack();
  await page.waitForURL((url) => url.pathname === "/");
  await expect(page.locator("html")).toHaveAttribute("lang", /^ha/);
  await expect(page.getByRole("contentinfo").getByText(HAUSA_FOOTER)).toBeVisible();
  await expect(page.getByText(ENGLISH_FOOTER)).toHaveCount(0);
});

test("a language chosen on the website skips the app's language screen", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  await page.getByTestId("public-language").getByRole("button").click();
  await page.getByRole("option", { name: "Hausa" }).click();
  await expect(page.locator("html")).toHaveAttribute("lang", /^ha/);

  await page.goto("/o/start");
  await expect(page.getByTestId("ob1")).toBeVisible();
  await expect(page.getByTestId("o01")).toHaveCount(0);
});

test("a citizen gets one short intro before the first report, and only once", async ({ context, page }) => {
  await knownPhone(context);
  await page.goto("/o/new/what?as=citizen");
  await expect(page.getByTestId("c00")).toBeVisible();
  await expect(page.getByRole("heading", { level: 1, name: "Before you report" })).toBeVisible();

  // Back from the intro returns to the website.
  await page.getByTestId("back").click();
  await page.waitForURL((url) => url.pathname === "/");

  await page.goto("/o/new/what?as=citizen");
  await page.getByTestId("c00-start").click();
  await expect(page.getByTestId("o05")).toBeVisible();

  // The next report starts straight at the first step.
  await page.goto("/o/new/what?as=citizen");
  await expect(page.getByTestId("o05")).toBeVisible();
  await expect(page.getByTestId("c00")).toHaveCount(0);
});
