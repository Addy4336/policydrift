# Evidence checks (post hoc, exploratory)

One query per item and language. Matchers are cumulative. Unit cues are heuristic, with zero words exempt. Version requires both scheme and version. Entity uses either of two rare attribute prefixes within 200 characters before or 60 after. BM25 uses body only, alphanumeric tokens, k1=1.5 and b=0.75. Percentile intervals resample whole facts or schemes 10,000 times with seed 20261229. Few clusters limit precision.

| Split | Search | Matcher | Both | Number only | Ref only | Neither | Disagree % | Fact CI | Scheme CI |
|---|---|---|---|---|---|---|---|---|---|
| test | R1 | digits | 74 | 14 | 15 | 65 | 17.3 | 7.1-28.7 | 4.8-30.2 |
| test | R1 | words | 89 | 14 | 0 | 65 | 8.3 | 2.4-15.5 | 1.3-17.0 |
| test | R1 | unit | 89 | 14 | 0 | 65 | 8.3 | 2.4-15.5 | 1.3-17.0 |
| test | R1 | version | 89 | 10 | 0 | 69 | 6.0 | 0.6-12.6 | 0.6-13.3 |
| test | R1 | entity | 76 | 0 | 13 | 79 | 7.7 | 0.0-17.6 | 0.0-15.8 |
| English | BM25 | digits | 25 | 3 | 6 | 22 | 16.1 | 5.3-29.1 | 5.8-24.3 |
| English | BM25 | words | 31 | 3 | 0 | 22 | 5.4 | 0.0-12.3 | 1.7-9.3 |
| English | BM25 | unit | 31 | 3 | 0 | 22 | 5.4 | 0.0-12.3 | 1.7-9.3 |
| English | BM25 | version | 31 | 3 | 0 | 22 | 5.4 | 0.0-12.3 | 1.7-9.3 |
| English | BM25 | entity | 27 | 2 | 4 | 23 | 10.7 | 3.4-21.1 | 0.0-23.5 |
| English | E5 | digits | 33 | 2 | 5 | 16 | 12.5 | 3.6-24.1 | 4.8-20.0 |
| English | E5 | words | 38 | 2 | 0 | 16 | 3.6 | 0.0-8.8 | 0.0-8.6 |
| English | E5 | unit | 38 | 2 | 0 | 16 | 3.6 | 0.0-8.8 | 0.0-8.6 |
| English | E5 | version | 38 | 2 | 0 | 16 | 3.6 | 0.0-8.8 | 0.0-8.6 |
| English | E5 | entity | 33 | 0 | 5 | 18 | 8.9 | 0.0-20.0 | 0.0-18.4 |
| test | R2 | digits | 135 | 6 | 15 | 12 | 12.5 | 3.0-24.1 | 2.9-23.2 |
| test | R2 | words | 150 | 6 | 0 | 12 | 3.6 | 0.0-9.2 | 0.0-7.3 |
| test | R2 | unit | 112 | 6 | 38 | 12 | 26.2 | 13.1-40.0 | 3.6-56.2 |
| test | R2 | version | 112 | 6 | 38 | 12 | 26.2 | 13.1-40.0 | 3.6-56.2 |
| test | R2 | entity | 97 | 0 | 53 | 18 | 31.5 | 17.0-47.9 | 9.0-59.4 |
| test | R3 | digits | 77 | 18 | 18 | 55 | 21.4 | 8.3-36.3 | 7.4-34.1 |
| test | R3 | words | 95 | 18 | 0 | 55 | 10.7 | 2.4-21.8 | 2.3-20.0 |
| test | R3 | unit | 95 | 18 | 0 | 55 | 10.7 | 2.4-21.8 | 2.3-20.0 |
| test | R3 | version | 95 | 18 | 0 | 55 | 10.7 | 2.4-21.8 | 2.3-20.0 |
| test | R3 | entity | 84 | 1 | 11 | 72 | 7.1 | 0.6-16.4 | 0.0-14.9 |
| dev | R1 | digits | 51 | 14 | 4 | 15 | 21.4 | 6.0-40.5 | 3.3-60.0 |
| dev | R1 | words | 55 | 14 | 0 | 15 | 16.7 | 2.4-35.7 | 3.3-45.2 |
| dev | R1 | unit | 55 | 14 | 0 | 15 | 16.7 | 2.4-35.7 | 3.3-45.2 |
| dev | R1 | version | 55 | 12 | 0 | 17 | 14.3 | 2.4-29.8 | 3.3-40.5 |
| dev | R1 | entity | 55 | 11 | 0 | 18 | 13.1 | 1.2-28.6 | 2.2-40.5 |
| dev | R2 | digits | 71 | 3 | 5 | 5 | 9.5 | 0.0-22.6 | 0.0-31.8 |
| dev | R2 | words | 76 | 3 | 0 | 5 | 3.6 | 0.0-9.5 | 0.0-9.1 |
| dev | R2 | unit | 76 | 3 | 0 | 5 | 3.6 | 0.0-9.5 | 0.0-9.1 |
| dev | R2 | version | 76 | 3 | 0 | 5 | 3.6 | 0.0-9.5 | 0.0-9.1 |
| dev | R2 | entity | 74 | 3 | 2 | 5 | 6.0 | 0.0-13.1 | 1.3-13.3 |
| dev | R3 | digits | 51 | 16 | 5 | 12 | 25.0 | 7.1-46.4 | 5.6-64.6 |
| dev | R3 | words | 56 | 16 | 0 | 12 | 19.0 | 2.4-39.3 | 5.6-45.2 |
| dev | R3 | unit | 56 | 16 | 0 | 12 | 19.0 | 2.4-39.3 | 5.6-45.2 |
| dev | R3 | version | 56 | 16 | 0 | 12 | 19.0 | 2.4-39.3 | 5.6-45.2 |
| dev | R3 | entity | 56 | 15 | 0 | 13 | 17.9 | 2.4-36.9 | 5.6-39.6 |

## R3 sensitivity and automatic answer labels

Digits minus reference coverage, fact bootstrap 95% interval -17.3 to 15.8 points. Exact ties in 3.2% of draws.

| Test queries | Matcher | Both | Number only | Ref only | Neither |
|---|---|---|---|---|---|
| All | digits | 77 | 18 | 18 | 55 |
| All | words | 95 | 18 | 0 | 55 |
| en | digits | 27 | 5 | 6 | 18 |
| en | words | 33 | 5 | 0 | 18 |
| gu | digits | 24 | 7 | 6 | 19 |
| gu | words | 30 | 7 | 0 | 19 |
| hi | digits | 26 | 6 | 6 | 18 |
| hi | words | 32 | 6 | 0 | 18 |
| Without gst | digits | 59 | 9 | 12 | 55 |
| Without gst | words | 71 | 9 | 0 | 55 |
| Without income-tax-new-regime | digits | 43 | 14 | 12 | 54 |
| Without income-tax-new-regime | words | 55 | 14 | 0 | 54 |
| Without msp-kharif | digits | 77 | 18 | 18 | 31 |
| Without msp-kharif | words | 95 | 18 | 0 | 31 |
| Without msp-rabi | digits | 77 | 18 | 18 | 31 |
| Without msp-rabi | words | 95 | 18 | 0 | 31 |
| Without nmmss | digits | 71 | 18 | 18 | 55 |
| Without nmmss | words | 89 | 18 | 0 | 55 |
| Without scss-mis | digits | 65 | 18 | 12 | 55 |
| Without scss-mis | words | 77 | 18 | 0 | 55 |
| Without two disputed KCC amounts | digits | 75 | 14 | 18 | 49 |
| Without two disputed KCC amounts | words | 93 | 14 | 0 | 49 |
| Without KCC | digits | 70 | 13 | 18 | 49 |
| Without KCC | words | 88 | 13 | 0 | 49 |

| Group | Filter | Facts | Answers | Current | Stale | Refusal | Other |
|---|---|---|---|---|---|---|---|
| All | digits | 17 | 190 | 144 | 13 | 26 | 7 |
| All | words | 20 | 226 | 179 | 13 | 26 | 8 |
| All | reference | 19 | 190 | 174 | 8 | 0 | 8 |
| Without KCC | digits | 14 | 166 | 125 | 8 | 26 | 7 |
| Without KCC | words | 17 | 202 | 160 | 8 | 26 | 8 |
| Without KCC | reference | 17 | 176 | 160 | 8 | 0 | 8 |

| Distinct fact and unordered IDs | Both | Number only | Ref only | Neither |
|---|---|---|---|---|
| digits | 42 | 12 | 6 | 28 |
| words | 48 | 12 | 0 | 28 |

## Cross-scheme occurrence, not verified false positives

R1 macro average over facts (digits, words), unordered sets: 13.2%, 16.3%

R3 macro average over facts (digits, words), unordered sets: 11.5%, 14.9%

| Fact | Kind | Other tagged passages | Digits | Words |
|---|---|---|---|---|
| pmuy-subsidy-per-cylinder | inr | 222 | 2 | 2 |
| pmuy-refills-per-year | count | 222 | 18 | 25 |
| rural-guaranteed-days | days | 228 | 1 | 1 |
| svanidhi-first-loan | inr | 238 | 2 | 2 |
| svanidhi-second-loan | inr | 238 | 2 | 2 |
| pmay-mig-income-ceiling | inr | 225 | 2 | 3 |
| pmay-interest-subsidy-tenure | years | 225 | 19 | 19 |
| tax-basic-exemption | inr | 204 | 0 | 0 |
| tax-top-rate-threshold | inr | 204 | 0 | 0 |
| tax-standard-deduction | inr | 204 | 0 | 0 |
| tax-no-tax-income-limit | inr | 204 | 1 | 1 |
| mudra-max-loan | inr | 224 | 4 | 4 |
| scss-max-deposit | inr | 241 | 1 | 1 |
| mis-single-account-limit | inr | 241 | 4 | 4 |
| mis-joint-account-limit | inr | 241 | 2 | 2 |
| nmmss-income-ceiling | inr | 237 | 0 | 0 |
| cg-stcg-111a-rate | percent | 236 | 11 | 11 |
| cg-ltcg-112a-rate | percent | 236 | 0 | 0 |
| cg-ltcg-other-rate | percent | 236 | 0 | 0 |
| cg-112a-exemption-limit | inr | 236 | 0 | 0 |
| cg-holding-gold-unlisted-months | months | 236 | 2 | 2 |
| cg-holding-business-trust-months | months | 236 | 18 | 18 |
| gst-uht-milk-rate | percent | 223 | 4 | 9 |
| gst-ice-cream-rate | percent | 223 | 29 | 36 |
| gst-namkeen-rate | percent | 223 | 29 | 36 |
| gst-almonds-rate | percent | 223 | 29 | 36 |
| gst-chocolate-rate | percent | 223 | 29 | 36 |
| kcc-short-term-loan-limit | inr | 219 | 11 | 11 |
| kcc-fisheries-allied-limit | inr | 219 | 11 | 11 |
| kcc-collateral-free-limit | inr | 219 | 0 | 1 |
| msp-kharif-paddy-common | inr | 236 | 0 | 0 |
| msp-kharif-tur | inr | 236 | 0 | 0 |
| msp-kharif-cotton-medium | inr | 236 | 0 | 0 |
| msp-kharif-groundnut | inr | 236 | 0 | 0 |
| msp-rabi-wheat | inr | 239 | 0 | 0 |
| msp-rabi-gram | inr | 239 | 0 | 0 |
| msp-rabi-mustard | inr | 239 | 0 | 0 |
| msp-rabi-lentil | inr | 239 | 0 | 0 |
| tds-rent-threshold | inr | 204 | 4 | 4 |
| tds-senior-interest-threshold | inr | 204 | 4 | 7 |
| updated-return-years | years | 204 | 13 | 18 |
| charitable-trust-registration-years | years | 204 | 10 | 10 |

Median words match for inr (27 facts) is 0.4%.

Median words match for counts (7 facts) is 7.6%.

Median words match for percent (8 facts) is 10.4%.

## R1 depth

| k | Matcher | Both | Number only | Ref only | Neither | % | Low | High |
|---|---|---|---|---|---|---|---|---|
| 1 | digits | 33 | 19 | 12 | 104 | 18.5 | 7.7 | 30.4 |
| 1 | words | 45 | 19 | 0 | 104 | 11.3 | 3.0 | 21.1 |
| 2 | digits | 48 | 18 | 16 | 86 | 20.2 | 8.3 | 33.9 |
| 2 | words | 64 | 18 | 0 | 86 | 10.7 | 3.0 | 21.5 |
| 4 | digits | 74 | 14 | 15 | 65 | 17.3 | 7.1 | 28.7 |
| 4 | words | 89 | 14 | 0 | 65 | 8.3 | 2.4 | 15.5 |
| 8 | digits | 100 | 9 | 11 | 48 | 11.9 | 3.6 | 21.8 |
| 8 | words | 111 | 9 | 0 | 48 | 5.4 | 0.6 | 11.5 |
| 12 | digits | 116 | 6 | 10 | 36 | 9.5 | 2.4 | 18.7 |
| 12 | words | 126 | 6 | 0 | 36 | 3.6 | 0.0 | 8.0 |
| 20 | digits | 142 | 2 | 4 | 20 | 3.6 | 0.6 | 8.0 |
| 20 | words | 146 | 2 | 0 | 20 | 1.2 | 0.0 | 2.9 |

## Expired retrievals in 168 queries, seeds 0-999, 25% target mask

Percentiles describe mask variation only. The original seed is shown separately.

| Mode | Original | Masked | 2.5% | Median | 97.5% |
|---|---|---|---|---|---|
| missing | 82 | 65/247 | 37.0 | 92.0 | 140.025 |
| wrong | 94 | 65/247 | 50.0 | 108.0 | 148.0 |
