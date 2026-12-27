import { expect, test } from "@playwright/test";

test("the primary action stays ahead of examples at phone widths in each language", async ({page}) => {
  await page.emulateMedia({colorScheme:"dark", reducedMotion:"reduce"});
  await page.route("**/api/examples", route => route.fulfill({json: {
    en:["What is the second loan limit?"], hi:["दूसरे ऋण की सीमा क्या है?"], gu:["બીજી લોનની મર્યાદા કેટલી છે?"]
  }}));
  await page.setViewportSize({width: 360, height: 800});
  await page.goto("/");
  for (const lang of ["en", "hi", "gu"]) {
    await page.locator(`form button[lang="${lang}"]`).first().click();
    await expect(page.locator("html")).toHaveAttribute("lang",lang);
    await expect(page.locator("button[type=submit]")).toBeInViewport({ratio:1});
    await expect(page.locator('a[href*="pm-svanidhi"]').first()).toContainText("₹25,000");
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  }
});
