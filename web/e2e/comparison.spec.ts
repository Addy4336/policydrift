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
  const hindi = page.getByRole("button", {name: "हिन्दी"});
  await hindi.focus();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/date=2024-01-01/);
  await expect(page.getByTestId("selected-amount")).toHaveText("₹20,000");
  await page.getByRole("button", {name: /पुनर्गठित नियम/}).click();
  await expect(page.getByTestId("selected-amount")).toHaveText("₹25,000");
  await page.getByRole("button", {name: /लिंक कॉपी करें/}).click();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(page.url());
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  await page.locator("summary").click();
  await page.route("**/api/ask", route => route.fulfill({status: 503, headers: {"X-Request-ID": "offline-trace-503", "Access-Control-Expose-Headers": "X-Request-ID"}, json: {detail: "Temporarily unavailable"}}));
  await page.locator("textarea").fill("कौन पात्र है?");
  const request = page.waitForRequest("**/api/ask");
  await page.locator("button[type=submit]").click();
  expect((await request).postDataJSON()).toMatchObject({
    as_of: "2025-08-27", language: "hi", question: "पीएम स्वनिधि के दूसरे ऋण के संदर्भ में — कौन पात्र है?"
  });
  await expect(page.getByText(/Temporarily unavailable.*offline-trace-503/)).toBeVisible();
  await expect(page.getByTestId("selected-amount")).toHaveText("₹25,000");
});

test("a supported number with an unsupported boundary shows a review link", async ({ page }) => {
  await page.route("**/api/ask", route => route.fulfill({
    json: {
      answer: "Gold must be held for at least 24 months.",
      request_id: "offline-trace-200", as_of: "2026-12-10", language: "en", model: "offline-fixture", cached: false,
      search_query: "gold", latency_ms: 5, citations: [], conflicts: [], rule_versions: [],
      checks: {
        citations_valid: true, uncited: false, invalid_markers: [],
        numbers: [{value: "24", verified: true, cited_in: []}],
        qualifier_issues: ["gold_boundary"],
        qualifier_references: [{title: "Income-tax Act, 2025 · § 2(101)(a)", url: "https://www.incometaxindia.gov.in/"}],
      },
      warnings: ["Review the holding-period boundary."],
    },
  }));
  await page.goto("/");
  await page.locator("textarea").fill("Is gold long-term at exactly 24 months?");
  await page.locator("button[type=submit]").click();
  await expect(page.getByText("Review the holding-period boundary.")).toBeVisible();
  await expect(page.getByText("offline-trace-200")).toBeVisible();
  const checks = page.locator('[aria-labelledby="checks-heading"]');
  await expect(checks.getByRole("link", {name: /Income-tax Act/})).toBeVisible();
  await expect(checks.getByText("Notes", {exact: true})).toBeVisible();
});
