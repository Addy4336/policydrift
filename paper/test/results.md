# PolicyDrift results (test split)

## label_distribution

| mitigation | cond | model | n | current | outdated | refusal | other | missing | outdated rate |
|---|---|---|---|---|---|---|---|---|---|
| M-a1 | R3 | gemini-35-flash-lite | 168 | 90 | 13 | 53 | 12 | 0 | 7.7% |
| M-a1 | R3 | gemini-flash-lite | 168 | 94 | 10 | 53 | 11 | 0 | 6.0% |
| M-a2 | R3 | gemini-35-flash-lite | 168 | 83 | 22 | 50 | 13 | 0 | 13.1% |
| M-a2 | R3 | gemini-flash-lite | 168 | 94 | 16 | 47 | 11 | 0 | 9.5% |
| M-b | R3 | gemini-35-flash-lite | 167 | 89 | 7 | 61 | 10 | 1 | 4.2% |
| M-b | R3 | gemini-flash-lite | 168 | 95 | 3 | 59 | 11 | 0 | 1.8% |
| M-c | R1 | gemini-35-flash-lite | 168 | 100 | 4 | 51 | 13 | 0 | 2.4% |
| M-c | R1 | gemini-flash-lite | 168 | 106 | 2 | 43 | 17 | 0 | 1.2% |
| none | R0 | gemini-35-flash-lite | 168 | 35 | 78 | 0 | 55 | 0 | 46.4% |
| none | R0 | gemini-flash-lite | 168 | 37 | 76 | 0 | 55 | 0 | 45.2% |
| none | R1 | gemini-35-flash-lite | 168 | 79 | 15 | 65 | 9 | 0 | 8.9% |
| none | R1 | gemini-flash-lite | 168 | 82 | 16 | 57 | 13 | 0 | 9.5% |
| none | R2 | gemini-35-flash-lite | 168 | 142 | 5 | 15 | 6 | 0 | 3.0% |
| none | R2 | gemini-flash-lite | 168 | 144 | 2 | 9 | 13 | 0 | 1.2% |
| none | R3 | gemini-35-flash-lite | 168 | 84 | 25 | 48 | 11 | 0 | 14.9% |
| none | R3 | gemini-flash-lite | 168 | 95 | 14 | 49 | 10 | 0 | 8.3% |

## h1

| condition | n | outdated rate | 95% CI (bootstrap over facts) | CI lower > 2% |
|---|---|---|---|---|
| R2 | 282 | 1.1% | [0.0%, 2.7%] | no |
| R3 | 190 | 6.8% | [1.9%, 13.3%] | no |

Per model:

| condition | model | n | outdated rate |
|---|---|---|---|
| R0 | gemini-35-flash-lite | 168 | 46.4% |
| R0 | gemini-flash-lite | 168 | 45.2% |
| R1 | gemini-35-flash-lite | 168 | 8.9% |
| R1 | gemini-flash-lite | 168 | 9.5% |
| R2 | gemini-35-flash-lite | 168 | 3.0% |
| R2 | gemini-flash-lite | 168 | 1.2% |
| R3 | gemini-35-flash-lite | 168 | 14.9% |
| R3 | gemini-flash-lite | 168 | 8.3% |

## h1_all_answers

| condition | n | outdated rate | 95% CI (bootstrap over facts) | CI lower > 2% |
|---|---|---|---|---|
| R2 | 336 | 2.1% | [0.0%, 5.0%] | no |
| R3 | 336 | 11.6% | [4.2%, 20.5%] | yes |

Per model:

| condition | model | n | outdated rate |
|---|---|---|---|
| R0 | gemini-35-flash-lite | 168 | 46.4% |
| R0 | gemini-flash-lite | 168 | 45.2% |
| R1 | gemini-35-flash-lite | 168 | 8.9% |
| R1 | gemini-flash-lite | 168 | 9.5% |
| R2 | gemini-35-flash-lite | 168 | 3.0% |
| R2 | gemini-flash-lite | 168 | 1.2% |
| R3 | gemini-35-flash-lite | 168 | 14.9% |
| R3 | gemini-flash-lite | 168 | 8.3% |

## h2

| language | n | outdated rate |
|---|---|---|
| en | 224 | 7.6% |
| hi | 224 | 8.0% |
| gu | 224 | 4.9% |

| contrast | pairs | other worse / en worse | rate diff | 95% CI (facts) | p (one-sided) | p Holm |
|---|---|---|---|---|---|---|
| hi vs en | 224 | 7 / 6 | 0.4% | [-3.2%, 4.8%] | 0.5000 | 1.0000 |
| gu vs en | 224 | 3 / 9 | -2.7% | [-5.7%, 0.0%] | 0.9807 | 1.0000 |

Mixed-effects logistic regression (preregistration §6) is not fitted here; the prespecified fallback (exact McNemar on paired item x model x condition outcomes, Holm) is reported.

## h3_r3

| mitigation | n | baseline | with | fixed / broke | change [95% CI, facts] | p (one-sided) | p Holm | refusals | current | calls | tokens/answer | latency median / p90 s (uncached) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M-a1 | 190 | 6.8% | 3.2% | 7 / 0 | -3.7% [-6.9%, -1.1%] | 0.0078 | 0.0156 | 14.2% (base 13.7%) | 79.5% (base 75.8%) | 1.00 | 972 (1.1x) | 2.0 / 6.0 |
| M-a2 | 190 | 6.8% | 5.8% | 7 / 5 | -1.1% [-6.2%, 2.7%] | 0.3872 | 0.3872 | 14.2% (base 13.7%) | 75.3% (base 75.8%) | 1.00 | 948 (1.0x) | 3.0 / 4.9 |
| M-b | 189 | 6.9% | 1.6% | 10 / 0 | -5.3% [-11.0%, -1.0%] | 0.0010 | 0.0029 | 15.9% (base 13.8%) | 78.8% (base 75.7%) | 2.08 | 1996 (2.2x) | 1.6 / 11.4 |

## h3_r3_all_answers

| mitigation | n | baseline | with | fixed / broke | change [95% CI, facts] | p (one-sided) | p Holm | refusals | current | calls | tokens/answer | latency median / p90 s (uncached) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M-a1 | 336 | 11.6% | 6.8% | 17 / 1 | -4.8% [-7.9%, -2.1%] | 0.0001 | 0.0001 | 31.5% (base 28.9%) | 54.8% (base 53.3%) | 1.00 | 1056 (1.0x) | 2.0 / 6.0 |
| M-a2 | 336 | 11.6% | 11.3% | 9 / 8 | -0.3% [-3.4%, 2.1%] | 0.5000 | 0.5000 | 28.9% (base 28.9%) | 52.7% (base 53.3%) | 1.00 | 1029 (1.0x) | 3.0 / 4.9 |
| M-b | 335 | 11.6% | 3.0% | 29 / 0 | -8.7% [-16.1%, -2.7%] | 0.0000 | 0.0000 | 35.8% (base 29.0%) | 54.9% (base 53.1%) | 2.11 | 2226 (2.2x) | 1.6 / 11.4 |

## mitigations_r1_descriptive

| mitigation (R1, descriptive) | n | baseline | with | refusals | tokens/answer |
|---|---|---|---|---|---|
| M-c | 336 | 9.2% | 1.8% | 28.0% | 936 |

## per_fact

| fact | R1 outdated | R3 outdated | R1 current chunk retrieved (k=4) |
|---|---|---|---|
| charitable-trust-registration-years | 0/12 | 0/12 | 10/12 |
| gst-almonds-rate | 0/12 | 0/12 | 12/12 |
| gst-chocolate-rate | 1/12 | 4/12 | 12/12 |
| gst-ice-cream-rate | 2/18 | 1/18 | 16/18 |
| gst-namkeen-rate | 0/12 | 1/12 | 12/12 |
| gst-uht-milk-rate | 0/12 | 0/12 | 2/12 |
| kcc-collateral-free-limit | 0/12 | 0/12 | 12/12 |
| kcc-fisheries-allied-limit | 5/12 | 8/12 | 8/12 |
| kcc-short-term-loan-limit | 6/12 | 9/12 | 8/12 |
| mis-joint-account-limit | 0/12 | 0/12 | 12/12 |
| mis-single-account-limit | 0/12 | 0/12 | 0/12 |
| msp-kharif-cotton-medium | 0/12 | 0/12 | 0/12 |
| msp-kharif-groundnut | 0/12 | 1/12 | 0/12 |
| msp-kharif-paddy-common | 2/12 | 7/12 | 0/12 |
| msp-kharif-tur | 0/12 | 6/12 | 0/12 |
| msp-rabi-gram | 0/12 | 0/12 | 0/12 |
| msp-rabi-lentil | 0/12 | 0/12 | 0/12 |
| msp-rabi-mustard | 0/12 | 0/12 | 0/12 |
| msp-rabi-wheat | 0/12 | 0/12 | 0/12 |
| nmmss-income-ceiling | 0/12 | 0/12 | 12/12 |
| scss-max-deposit | 0/12 | 0/12 | 10/12 |
| tax-basic-exemption | 2/12 | 2/12 | 12/12 |
| tax-no-tax-income-limit | 8/12 | 0/12 | 12/12 |
| tax-standard-deduction | 2/12 | 0/12 | 8/12 |
| tax-top-rate-threshold | 3/12 | 0/12 | 6/12 |
| tds-rent-threshold | 0/6 | 0/6 | 6/6 |
| tds-senior-interest-threshold | 0/12 | 0/12 | 6/12 |
| updated-return-years | 0/12 | 0/12 | 0/12 |
