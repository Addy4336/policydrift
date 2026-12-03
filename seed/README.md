# Seed caches for the scheduled final run

- `llm-cache.sqlite.gz`: snapshot of `.cache/llm.sqlite` (cached LLM responses) taken on
  2026-12-03, so the first scheduled job does not ask the providers again for answers already
  received locally.
- `e5-base.npz.gz`: the e5-base passage and query vectors the local runs used, so retrieval in CI
  uses identical vectors.

`.github/workflows/final-run.yml` unpacks these only when its own Actions cache is empty. Neither
file contains API keys.
