import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";

test("research separates denominators and filters generated outcomes on mobile", async ({ page }) => {
  const dev = readFileSync("../paper/dev/results.md", "utf8");
  await page.route("**/api/results", route => route.fulfill({ json: { dev, test: null } }));
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto("/research");

  await expect(page.getByText("Test report unavailable")).toBeVisible();
  const split = page.getByRole("region", { name: "Development split", exact: true });
  await expect(split.getByText(/not confirmatory/)).toBeVisible();
  await expect(split.getByText("Limitations.")).toBeVisible();
  const view = split.getByRole("combobox", { name: "Results table" });
  const table = split.getByRole("table");
  await expect(table.getByRole("row", { name: /R3 201 10\.0%/ })).toBeVisible();
  await view.selectOption({ label: "H1 · All answers" });
  await expect(table.getByRole("row", { name: /R3 252 24\.2%/ })).toBeVisible();
  await expect(split.getByText(/even when retrieval missed/)).toBeVisible();

  await view.selectOption({ label: "Outcomes by run" });
  await split.getByRole("combobox", { name: "Condition", exact: true }).selectOption("R3");
  await split.getByRole("combobox", { name: "Model", exact: true }).selectOption("groq-gpt-oss-20b");
  await expect(table.getByRole("row")).toHaveCount(2);
  await expect(table.getByRole("row", { name: /none R3 groq-gpt-oss-20b 84 .*31\.0%/ })).toBeVisible();
  await split.getByRole("combobox", { name: "Mitigation", exact: true }).selectOption("M-a1");
  await expect(split.getByRole("status")).toContainText("No matching rows");
  await split.getByRole("button", { name: "Reset filters" }).press("Enter");
  await expect(split.getByRole("status")).toHaveText("Showing 32 of 32 rows");
  await expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
});

test("published test report retains the matched checker denominator", async ({ page }) => {
  const report = (split: string) => readFileSync(`../paper/${split}/results.md`, "utf8");
  await page.route("**/api/results", route => route.fulfill({ json: { dev: report("dev"), test: report("test") } }));
  await page.goto("/research");
  const split = page.getByRole("region", {name: "Test split", exact: true});
  await expect(split.getByRole("row", {name: /R3 190 6\.8%/})).toBeVisible();
  await split.getByLabel("Results table").selectOption({label: "H3 · R3 with current value retrieved"});
  await split.getByRole("combobox", {name: "Mitigation", exact: true}).selectOption("M-b");
  await expect(split.getByRole("row", {name: /M-b 189 6\.9% 1\.6%/})).toBeVisible();
});
