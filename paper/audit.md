# Exploratory R3 audit

All 2,688 retrieval records, published tables and report match the replay.
Numeric uses the frozen number match. Cited requires a chunk with the curated current quotation. Alternative supporting passages can be missed. Ex KCC pair removes only the disputed crop and allied limits. Counts show matched baseline → arm.
Intervals use 10,000 paired fact resamples. One-sided sign tests count facts by net stale change, discard ties and adjust across three arms within each cohort. Cohorts overlap. No adjustment across cohorts. Facts may share a scheme.

| Cohort | Arm | Pairs | Facts | Stale | Current | Refusal | Other | Change pp [95% CI] | Facts better/worse | Holm p |
|---|---|---|---|---|---|---|---|---|---|---|
| numeric | M-a1 | 190 | 17 | 13 → 6 | 144 → 151 | 26 → 27 | 7 → 6 | -3.7 [-6.9, -1.1] | 5/0 | 0.0938 |
| numeric | M-a2 | 190 | 17 | 13 → 11 | 144 → 143 | 26 → 27 | 7 → 9 | -1.1 [-6.2, 2.7] | 2/3 | 0.8125 |
| numeric | M-b | 189 | 17 | 13 → 3 | 143 → 149 | 26 → 30 | 7 → 7 | -5.3 [-11.0, -1.0] | 5/0 | 0.0938 |
| numeric ex KCC pair | M-a1 | 178 | 15 | 8 → 2 | 137 → 143 | 26 → 27 | 7 → 6 | -3.4 [-6.6, -0.6] | 4/0 | 0.1875 |
| numeric ex KCC pair | M-a2 | 178 | 15 | 8 → 6 | 137 → 136 | 26 → 27 | 7 → 9 | -1.1 [-6.6, 2.8] | 2/3 | 0.8125 |
| numeric ex KCC pair | M-b | 177 | 15 | 8 → 3 | 136 → 140 | 26 → 27 | 7 → 7 | -2.8 [-6.6, 0.0] | 3/0 | 0.2500 |
| cited | M-a1 | 190 | 19 | 8 → 2 | 174 → 178 | 0 → 1 | 8 → 9 | -3.2 [-6.5, -0.5] | 4/0 | 0.1875 |
| cited | M-a2 | 190 | 19 | 8 → 7 | 174 → 172 | 0 → 1 | 8 → 10 | -0.5 [-5.8, 3.4] | 2/4 | 0.8906 |
| cited | M-b | 189 | 19 | 8 → 3 | 173 → 177 | 0 → 1 | 8 → 8 | -2.6 [-6.4, 0.0] | 3/0 | 0.2500 |
| cited ex KCC pair | M-a1 | 186 | 18 | 8 → 2 | 170 → 174 | 0 → 1 | 8 → 9 | -3.2 [-6.5, -0.5] | 4/0 | 0.1875 |
| cited ex KCC pair | M-a2 | 186 | 18 | 8 → 7 | 170 → 168 | 0 → 1 | 8 → 10 | -0.5 [-6.1, 3.4] | 2/4 | 0.8906 |
| cited ex KCC pair | M-b | 185 | 18 | 8 → 3 | 169 → 173 | 0 → 1 | 8 → 8 | -2.7 [-6.6, 0.0] | 3/0 | 0.2500 |
| all | M-a1 | 336 | 28 | 39 → 23 | 179 → 184 | 97 → 106 | 21 → 23 | -4.8 [-7.9, -2.1] | 9/0 | 0.0059 |
| all | M-a2 | 336 | 28 | 39 → 38 | 179 → 177 | 97 → 97 | 21 → 24 | -0.3 [-3.4, 2.1] | 3/5 | 0.8555 |
| all | M-b | 335 | 28 | 39 → 10 | 178 → 184 | 97 → 120 | 21 → 21 | -8.7 [-16.1, -2.7] | 8/0 | 0.0078 |
| all ex KCC pair | M-a1 | 312 | 26 | 22 → 9 | 172 → 176 | 97 → 104 | 21 → 23 | -4.2 [-7.4, -1.6] | 7/0 | 0.0234 |
| all ex KCC pair | M-a2 | 312 | 26 | 22 → 22 | 172 → 170 | 97 → 96 | 21 → 24 | 0.0 [-3.4, 2.5] | 2/5 | 0.9375 |
| all ex KCC pair | M-b | 311 | 26 | 22 → 3 | 171 → 175 | 97 → 113 | 21 → 20 | -6.1 [-12.5, -1.3] | 6/0 | 0.0312 |

## Where the baseline stale answers went (matched R3 only)

| Numeric | Arm | Stale at baseline | Current | Refusal | Other | Still stale |
|---|---|---|---|---|---|---|
| True | M-a1 | 13 | 7 | 0 | 0 | 6 |
| True | M-a2 | 13 | 7 | 0 | 0 | 6 |
| True | M-b | 13 | 7 | 3 | 0 | 3 |
| False | M-a1 | 26 | 0 | 8 | 2 | 16 |
| False | M-a2 | 26 | 0 | 2 | 0 | 24 |
| False | M-b | 26 | 0 | 18 | 1 | 7 |

## Checker vs date prompt (exploratory, two-sided answer-level McNemar, unadjusted)

| Cohort | Pairs | Only prompt stale | Only checker stale | p |
|---|---|---|---|---|
| numeric | 189 | 5 | 2 | 0.453 |
| numeric ex KCC pair | 177 | 1 | 2 | 1.000 |
| cited | 189 | 1 | 2 | 1.000 |
| cited ex KCC pair | 185 | 1 | 2 | 1.000 |
| all | 335 | 15 | 2 | 0.002 |
| all ex KCC pair | 311 | 8 | 2 | 0.109 |

## Baseline coverage by fact (answer slots, repeated across models)

| Fact | Slots | Numeric | Cited | Numeric only | Cited only |
|---|---|---|---|---|---|
| charitable-trust-registration-years | 12 | 12 | 12 | 0 | 0 |
| gst-almonds-rate | 12 | 12 | 10 | 2 | 0 |
| gst-chocolate-rate | 12 | 12 | 12 | 0 | 0 |
| gst-ice-cream-rate | 18 | 18 | 2 | 16 | 0 |
| gst-namkeen-rate | 12 | 12 | 12 | 0 | 0 |
| gst-uht-milk-rate | 12 | 0 | 12 | 0 | 12 |
| kcc-collateral-free-limit | 12 | 12 | 10 | 2 | 0 |
| kcc-fisheries-allied-limit | 12 | 8 | 4 | 4 | 0 |
| kcc-short-term-loan-limit | 12 | 4 | 0 | 4 | 0 |
| mis-joint-account-limit | 12 | 12 | 12 | 0 | 0 |
| mis-single-account-limit | 12 | 0 | 12 | 0 | 12 |
| msp-kharif-cotton-medium | 12 | 0 | 0 | 0 | 0 |
| msp-kharif-groundnut | 12 | 0 | 0 | 0 | 0 |
| msp-kharif-paddy-common | 12 | 0 | 0 | 0 | 0 |
| msp-kharif-tur | 12 | 0 | 0 | 0 | 0 |
| msp-rabi-gram | 12 | 0 | 0 | 0 | 0 |
| msp-rabi-lentil | 12 | 0 | 0 | 0 | 0 |
| msp-rabi-mustard | 12 | 0 | 0 | 0 | 0 |
| msp-rabi-wheat | 12 | 0 | 0 | 0 | 0 |
| nmmss-income-ceiling | 12 | 12 | 12 | 0 | 0 |
| scss-max-deposit | 12 | 12 | 12 | 0 | 0 |
| tax-basic-exemption | 12 | 12 | 12 | 0 | 0 |
| tax-no-tax-income-limit | 12 | 12 | 12 | 0 | 0 |
| tax-standard-deduction | 12 | 12 | 12 | 0 | 0 |
| tax-top-rate-threshold | 12 | 10 | 10 | 0 | 0 |
| tds-rent-threshold | 6 | 6 | 6 | 0 | 0 |
| tds-senior-interest-threshold | 12 | 12 | 4 | 8 | 0 |
| updated-return-years | 12 | 0 | 12 | 0 | 12 |
