import { expect, test } from "@playwright/test";
import { ask, DEMO_FIXTURES, getExamples } from "../src/lib/api";
import { askFixture, examplesFixture } from "../src/lib/fixtures";

const question = { question: "Who qualifies?", language: "en" } as const;
const answer = askFixture(question, "2024-01-01");

test.describe("offline API", () => {
  const originalFetch = globalThis.fetch;
  test.afterEach(() => { globalThis.fetch = originalFetch; });

  test("cancellation before and during a request stays distinct from network failure", async () => {
    const controller = new AbortController();
    let calls = 0;
    globalThis.fetch = async (_, init) => {
      calls++;
      const signal = init!.signal!;
      return new Promise<Response>((_, reject) => {
        signal.addEventListener("abort", () => reject(signal.reason), { once: true });
      });
    };
    const pending = ask(question, controller.signal);
    controller.abort();
    await expect(pending).rejects.toMatchObject({ name: "AbortError" });
    await expect(getExamples(controller.signal)).rejects.toMatchObject({ name: "AbortError" });
    expect(calls).toBe(DEMO_FIXTURES ? 0 : 1);
  });

  test("HTTP failures retain status and trace without leaking invalid input", async () => {
    test.skip(DEMO_FIXTURES);
    for (const [status, body, message] of [
      [503, "<html>upstream error</html>", "Request failed with HTTP 503."],
      [422, JSON.stringify({ detail: [{ input: "private" }] }), "The request was not valid. Check the question and date."],
      [429, JSON.stringify({ detail: "Try later" }), "Try later"],
    ] as const) {
      globalThis.fetch = async () => new Response(body, { status, headers: { "X-Request-ID": "trace" } });
      await expect(ask(question)).rejects.toMatchObject({ name: "ApiError", status, message, requestId: "trace" });
    }
  });

  test("invalid success bodies fail cleanly and a subsequent request succeeds", async () => {
    test.skip(DEMO_FIXTURES);
    for (const body of ["not JSON", "null", "{}", JSON.stringify({ ...answer, checks: { ...answer.checks, numbers: [null] } })]) {
      globalThis.fetch = async () => new Response(body, { headers: { "X-Request-ID": "trace" } });
      await expect(ask(question)).rejects.toMatchObject({ name: "ApiError", status: 200, requestId: "trace" });
    }
    globalThis.fetch = async () => { throw new TypeError("offline"); };
    await expect(ask(question)).rejects.toMatchObject({ name: "ApiError", status: 0 });
    globalThis.fetch = async () => Response.json(answer);
    await expect(ask(question)).resolves.toEqual(answer);
  });
});

test.describe("ask form", () => {
  test.beforeEach(async ({ page }) => {
    await page.route("**/api/examples", route => route.fulfill({ json: examplesFixture }));
  });

  test("language arrows wrap and all submission paths respect validation", async ({ page }) => {
    let calls = 0;
    await page.route("**/api/ask", route => {
      calls++;
      return route.fulfill({ json: answer });
    });
    await page.goto("/");
    await page.getByText(examplesFixture.en[0], { exact: true }).waitFor();
    const radios = page.getByRole("radiogroup").getByRole("radio");
    await radios.first().press("ArrowLeft");
    await expect(radios.last()).toBeFocused();
    await expect(radios.last()).toHaveAttribute("aria-checked", "true");
    await radios.last().press("ArrowRight");
    const field = page.locator("textarea");
    await field.fill(" a ");
    await field.press("Control+Enter");
    await expect(field).toHaveAttribute("aria-invalid", "true");
    await expect(field).toHaveAccessibleDescription("Enter at least 3 characters.");
    await field.fill(question.question);
    const date = page.locator('input[type=date]');
    await date.fill("2014-12-31");
    await field.press("Control+Enter");
    await expect(date).toBeFocused();
    await page.getByText(examplesFixture.en[0], { exact: true }).click();
    await expect(date).toBeFocused();
    expect(calls).toBe(0);
  });

  test("cancel releases the form and retry focuses the new answer", async ({ page }) => {
    let calls = 0;
    let release!: () => void;
    const held = new Promise<void>(resolve => { release = resolve; });
    await page.route("**/api/ask", async route => {
      if (++calls === 1) await held;
      await route.fulfill({ json: answer });
    });
    await page.goto("/");
    await page.getByText(examplesFixture.en[0], { exact: true }).waitFor();
    const field = page.locator("textarea");
    await field.fill(question.question);
    await field.press("Control+Enter");
    await expect.poll(() => calls).toBe(1);
    await field.press("Control+Enter");
    await page.getByRole("button", { name: "Cancel" }).click();
    release();
    await expect(field).toBeFocused();
    await expect(page.getByRole("main").getByRole("alert")).toHaveCount(0);
    await field.press("Control+Enter");
    await expect(page.locator('[role="region"][aria-labelledby="answer-heading"]')).toBeFocused();
    expect(calls).toBe(2);
  });
});

test("malformed public reports and scheme lists show recoverable errors", async ({page}) => {
  for (const path of ["results","schemes"]) {
    await page.route("**/api/"+path, route => route.fulfill({json:{dev:[], test:42}}));
    await page.goto(path === "results" ? "/research" : "/schemes");
    await expect(page.getByRole("main").getByRole("alert")).toContainText("invalid response");
  }
});
