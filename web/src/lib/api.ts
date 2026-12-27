// Typed client for the PolicyDrift FastAPI backend.
// With NEXT_PUBLIC_DEMO_FIXTURES=1 every call resolves from ./fixtures instead of the network.

import {
  askFixture,
  examplesFixture,
  healthFixture,
  resultsFixture,
  schemesFixture,
} from "./fixtures";
import { todayISO } from "./format";
import { LANGUAGES } from "./types";
import type { AskRequest, AskResponse, Examples, Health, Results, Scheme } from "./types";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/+$/, "");

export const DEMO_FIXTURES = process.env.NEXT_PUBLIC_DEMO_FIXTURES === "1";

export class ApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number, readonly requestId: string | null = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function delay<T>(value: T, ms: number, signal?: AbortSignal): Promise<T> {
  return new Promise((resolve, reject) => {
    signal?.throwIfAborted();
    const timer = setTimeout(() => {
      signal?.removeEventListener("abort", cancel);
      resolve(value);
    }, ms);
    function cancel() {
      clearTimeout(timer);
      reject(signal?.reason);
    }
    signal?.addEventListener("abort", cancel, { once: true });
  });
}

async function request<T>(path: string, init: RequestInit = {}, valid?: (data: T) => boolean): Promise<T> {
  const controller = new AbortController();
  const cancel = () => controller.abort(init.signal?.reason);
  init.signal?.throwIfAborted();
  init.signal?.addEventListener("abort", cancel, { once: true });
  // Allow for the model client's 120-second timeout. Never retry a POST automatically.
  const timer = setTimeout(() => controller.abort(), init.method === "POST" ? 150_000 : 15_000);
  let requestId: string | null = null;
  try {
    const res = await fetch(`${API_URL}${path}`, {
      ...init,
      signal: controller.signal,
      headers: { Accept: "application/json", ...(init.body ? { "Content-Type": "application/json" } : {}) },
    });
    requestId = res.headers.get("X-Request-ID");
    const data = await res.json().catch(() => undefined);
    controller.signal.throwIfAborted();
    if (!res.ok) {
      let detail = `Request failed with HTTP ${res.status}.`;
      if (typeof data?.detail === "string" && data.detail.trim()) detail = data.detail;
      else if (Array.isArray(data?.detail)) detail = "The request was not valid. Check the question and date.";
      throw new ApiError(detail, res.status, requestId);
    }
    if (data == null || (valid && !valid(data))) {
      throw new ApiError("The API returned an invalid response. Please try again.", res.status, requestId);
    }
    return data;
  } catch (error) {
    init.signal?.throwIfAborted();
    if (controller.signal.aborted) throw new ApiError("The request timed out. Please try again.", 0, requestId);
    if (error instanceof ApiError) throw error;
    throw new ApiError("Could not reach the PolicyDrift API. Please try again.", 0);
  } finally {
    clearTimeout(timer);
    init.signal?.removeEventListener("abort", cancel);
  }
}

function strings(value: unknown): boolean {
  return Array.isArray(value) && value.every((item) => typeof item === "string");
}

// Check the structures used by the answer panels before handing them to React.
function validAnswer(data: AskResponse): boolean {
  const { checks } = data;
  return typeof data.answer === "string" && !!data.answer.trim() && LANGUAGES.includes(data.language)
    && typeof data.as_of === "string" && typeof data.model === "string" && typeof data.latency_ms === "number"
    && typeof data.cached === "boolean" && (data.request_id == null || typeof data.request_id === "string")
    && strings(data.warnings)
    && Array.isArray(data.citations) && data.citations.every((c) => Number.isInteger(c?.id) && typeof c.title === "string")
    && Array.isArray(data.conflicts) && data.conflicts.every((c) => typeof c?.title === "string")
    && Array.isArray(data.rule_versions) && data.rule_versions.every((v) => typeof v?.version === "string")
    && typeof checks?.citations_valid === "boolean" && typeof checks.uncited === "boolean"
    && Array.isArray(checks.invalid_markers) && checks.invalid_markers.every(Number.isInteger)
    && Array.isArray(checks.numbers) && checks.numbers.every((n) =>
      typeof n?.value === "string" && typeof n.verified === "boolean"
      && Array.isArray(n.cited_in) && n.cited_in.every(Number.isInteger))
    && (checks.qualifier_issues == null || strings(checks.qualifier_issues))
    && (checks.qualifier_references == null || (Array.isArray(checks.qualifier_references)
      && checks.qualifier_references.every((ref) => typeof ref?.title === "string" && typeof ref.url === "string")));
}

export function ask(body: AskRequest, signal?: AbortSignal): Promise<AskResponse> {
  if (DEMO_FIXTURES) return delay(askFixture(body, todayISO()), 700, signal);
  return request<AskResponse>("/api/ask", { method: "POST", body: JSON.stringify(body), signal }, validAnswer);
}

export function getSchemes(): Promise<Scheme[]> {
  if (DEMO_FIXTURES) return delay(schemesFixture, 150);
  return request<Scheme[]>("/api/schemes", {}, data => Array.isArray(data) && data.every(s =>
    typeof s?.id === "string" && typeof s.name === "string" && Array.isArray(s.versions)
    && s.versions.every((v: Scheme["versions"][number]) => typeof v?.id === "string"
      && typeof v.in_force === "boolean"
      && [v.effective_from, v.effective_to, v.announced_on].every(d => d == null || typeof d === "string"))));
}

export function getExamples(signal?: AbortSignal): Promise<Examples> {
  if (DEMO_FIXTURES) return delay(examplesFixture, 100, signal);
  return request<Examples>("/api/examples", { signal }, (data) => LANGUAGES.every((lang) => strings(data[lang])));
}

export function getResults(): Promise<Results> {
  if (DEMO_FIXTURES) return delay(resultsFixture, 150);
  return request<Results>("/api/results", {}, data =>
    typeof data.dev === "string" && (data.test === null || typeof data.test === "string"));
}

export function getHealth(): Promise<Health> {
  if (DEMO_FIXTURES) return delay(healthFixture, 50);
  return request<Health>("/api/health");
}
