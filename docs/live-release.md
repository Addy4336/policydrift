# Live release checks and model selection

The [15 public demo probes](../scripts/demo_eval.py) cover eight value questions, one misleading premise and six unsupported questions. They include English, Hindi, Gujarati and two historical dates. The [response log](live-release.csv) records the API results and cited chunk IDs. These are development checks and cannot establish a model ranking or confirm a paper hypothesis.

I used FastAPI TestClient against the candidate branch with lexical retrieval, the normal validation code and live provider calls. The first run used 32f4e5c. I then added the two safety fixes below. Qwen and the final targeted rerun used those fixes. The Groq default allows fallback from GPT-OSS 120B to 20B. I disabled fallback for the Gemini and Qwen comparisons. The groups ran with different pacing and available quotas. A 503 indicates a service failure. Its underlying provider error was not always available. Failed slots received one retry after a pause. The initial Groq F1 returned 503 and interrupted the test adapter before persistence. The CSV includes that event from the console trace.

## Results

| Route | Initial HTTP 503s | HTTP 200 after retries | Mechanical passes after retries |
|---|---:|---:|---:|
| Groq GPT-OSS 120B with 20B fallback | 4 | 15/15 | 14/15 |
| Gemini 3.1 Flash-Lite | 2 | 15/15 | 14/15 |
| Groq Qwen 3.8 27B | 6 | 15/15 | 15/15 |

Each route declined all six out-of-scope probes after retries. The eight value cases and F1 require an expected literal, attribution and a non-decline. All observed markers resolved to matching corpus metadata. A mechanical pass can still omit eligibility conditions. The checker flagged missing Tarun Plus eligibility on Gemini, Qwen and the separate Groq F1 rerun. The CSV preserves whitespace-normalized responses. Groq default includes fallback results and the interrupted F1 record reconstructed from its HTTP status. The two later Groq checks are excluded from the table.

## Evidence review

- A correct value needs an inline marker and a matching source URL, scheme, version and effective window. The validator checks these against archived chunks. A marker alone cannot establish every qualification or justify a generalization.
- A8 exposed a threshold gap. Gemini supplied “at least two years” where the stored gold passage says the period changed from 36 to 24 months. The literal matcher missed the duration and the original qualifier check missed the inclusive wording. Replaying the response now produces a review warning. Tests cover two, दो and બે. A bare duration still leaves the equality case open.
- F1 exposed a refusal containing an uncited amount. Explicit refusals with numerical claims now use a localized coverage message. A separate live rerun of A8 and F1 returned the expected values and citations. Stochastic reruns alone cannot prove the safeguard, so a deterministic regression test exercises the original failure.
- The PMUY and SVANidhi answers carry provisional-date warnings. Review conditions and boundaries separately from arithmetic. These checks validate behavior against the archive, with independent language and current-policy review still pending.

## Operating choice

Keep the existing Groq route for the demo and evaluate Gemini 3.1 Flash-Lite as a cross-provider fallback. Switching providers changes where user questions go. A model switch requires a repeat comparison with identical pacing, provider controls and independent labels for each language. Use the [Groq limits](https://console.groq.com/docs/rate-limits) and [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing) for planning. Multiple calls per translated question and large evidence passages make tokens per minute relevant alongside requests per minute.

The development laptop has 8 GB RAM and integrated graphics. Use CPU lexical retrieval locally. [Qwen3 0.6B](https://ollama.com/library/qwen3:0.6b) and [Gemma 3 1B](https://ollama.com/library/gemma3:1b) are potential local experiments for routing or query rewriting. Model downloads are smaller than total runtime memory. Neither was benchmarked here. [Hugging Face hosted inference](https://huggingface.co/docs/inference-providers/main/pricing) requires credits for free accounts.

## Repeating the checks

Run the candidate API locally with POLICYDRIFT_RETRIEVER=lexical and the intended free-tier credentials, then run this command from the repository root. It makes live calls. Inspect failed slots before retrying. The default CLI exercises the running API's configured fallback.

```sh
uv run --no-sync python scripts/demo_eval.py --api http://127.0.0.1:8000 --out .cache/release-check.json
```
