import { expect, test } from "@playwright/test";

test("a shared Gujarati comparison opens the historical second loan and its evidence", async ({ page }) => {
  await page.goto("/compare/pm-svanidhi?lang=gu&date=2024-01-01");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("બીજી લોન");
  await expect(page.getByTestId("selected-amount")).toHaveText("₹20,000");
  await expect(page.getByRole("link", { name: /PIB/ }).first()).toHaveAttribute("href", /1881759/);
});

test("mobile comparison preserves date on language change and sends a scoped follow-up", async ({ page, context }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("/compare/pm-svanidhi?lang=en&date=2024-01-01");
  await page.getByRole("button", { name: "हिन्दी" }).or(page.getByRole("button", { name: "हिंदी" })).click();
  await expect(page).toHaveURL(/date=2024-01-01/);
  await expect(page.getByTestId("selected-amount")).toHaveText("₹20,000");
  await page.getByRole("button", {name: /पुनर्गठित नियम/}).click();
  await expect(page.getByTestId("selected-amount")).toHaveText("₹25,000");
  await page.getByRole("button", {name: /लिंक कॉपी करें/}).click();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(page.url());
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  await page.locator("summary").click();
  await page.route("**/api/ask", route => route.fulfill({status: 503, json: {detail: "Temporarily unavailable"}}));
  await page.locator("textarea").fill("कौन पात्र है?");
  const request = page.waitForRequest("**/api/ask");
  await page.locator("button[type=submit]").click();
  expect((await request).postDataJSON()).toMatchObject({
    as_of: "2025-08-27", language: "hi", question: "पीएम स्वनिधि के दूसरे ऋण के संदर्भ में — कौन पात्र है?"
  });
  await expect(page.getByText("Temporarily unavailable")).toBeVisible();
  await expect(page.getByTestId("selected-amount")).toHaveText("₹25,000");
});
