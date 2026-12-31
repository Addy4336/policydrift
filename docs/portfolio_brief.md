# PolicyDrift for a portfolio or résumé

[Live demo](https://policydrift-lime.vercel.app) · [Source](https://github.com/Addy4336/policydrift) · [Version comparison](https://policydrift-lime.vercel.app/compare/pm-svanidhi?lang=en&date=2024-01-01)

## Portfolio card

PolicyDrift answers questions about Indian government schemes in English, Hindi and Gujarati. Pick a date to compare a rule before and after a change. Open a citation to check the source or see a warning when a figure or condition needs review.

## Résumé bullets

- Built and deployed a multilingual RAG assistant with FastAPI, Next.js and TypeScript on Vercel, serving 440 versioned passages from 66 official releases across 14 Indian policy areas.
- Implemented date-filtered BM25 retrieval, sentence-level numeric citation checks and rule-change detection for English, Hindi and Gujarati queries.
- Added request tracing, bounded caching, model fallback and GitHub Actions checks covering API behavior and Playwright browser flows.

## Interview walkthrough

Compare the second PM SVANidhi loan on 1 January 2024 and 1 November 2026. Show the citations and provisional date warning. Explain why older passages appear in the comparison but are excluded from generation. Try an unrelated question to demonstrate refusal.

The hosted app uses BM25 to fit the free serverless environment. The separate evaluation pipeline uses multilingual E5 and a frozen split by scheme. The 255 benchmark questions represent translations of 85 items. They are not 255 independent policy changes.

Describe the project as a deployed portfolio demo. Avoid claims of legal accuracy, universal citation correctness, production traffic, uptime guarantees or a published paper. [Release evidence](release-readiness.md) documents the checks and limits.
