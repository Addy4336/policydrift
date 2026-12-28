# Retrieval measurement supplement

Post hoc unless specified. No answer text, labels or judge calls are used.
Numeric means a parsed number equals the current target anywhere. Cited means a retrieved chunk carries the benchmark's exact source reference. Neither establishes semantic sufficiency. Each query counts once across answerers. Subsets below R3 are R3 only. Repeated facts and sources make these descriptive counts.

| Set | Queries or contexts | Both | Numeric only | Cited only | Neither | Disagree |
|---|---|---|---|---|---|---|
| R1 | 168 | 74 | 14 | 15 | 65 | 17.3% |
| R2 | 168 | 135 | 6 | 15 | 12 | 12.5% |
| R3 | 168 | 77 | 18 | 18 | 55 | 21.4% |
| en | 56 | 27 | 5 | 6 | 18 | 19.6% |
| hi | 56 | 26 | 6 | 6 | 18 | 21.4% |
| gu | 56 | 24 | 7 | 6 | 19 | 23.2% |
| Without disputed pair | 156 | 75 | 14 | 18 | 49 | 20.5% |
| Distinct fact + ordered context | 128 | 64 | 15 | 13 | 36 | 21.9% |
| Without gst | 135 | 59 | 9 | 12 | 55 | 15.6% |
| Without income-tax-new-regime | 123 | 43 | 14 | 12 | 54 | 21.1% |
| Without kcc-miss | 150 | 70 | 13 | 18 | 49 | 20.7% |
| Without msp-kharif | 144 | 77 | 18 | 18 | 31 | 25.0% |
| Without msp-rabi | 144 | 77 | 18 | 18 | 31 | 25.0% |
| Without nmmss | 162 | 71 | 18 | 18 | 55 | 22.2% |
| Without scss-mis | 150 | 65 | 18 | 12 | 55 | 20.0% |

## R1 cited-chunk recall by fact

Prespecified descriptive depths. Entries count queries retrieving at least one curated current reference among the first k English passages. No answers at k=8.

| Fact | Queries | Hits at 4 | Hits at 8 |
|---|---|---|---|
| charitable-trust-registration-years | 6 | 5 | 6 |
| gst-almonds-rate | 6 | 4 | 5 |
| gst-chocolate-rate | 6 | 6 | 6 |
| gst-ice-cream-rate | 9 | 3 | 5 |
| gst-namkeen-rate | 6 | 4 | 6 |
| gst-uht-milk-rate | 6 | 6 | 6 |
| kcc-collateral-free-limit | 6 | 6 | 6 |
| kcc-fisheries-allied-limit | 6 | 4 | 6 |
| kcc-short-term-loan-limit | 6 | 2 | 4 |
| mis-joint-account-limit | 6 | 6 | 6 |
| mis-single-account-limit | 6 | 6 | 6 |
| msp-kharif-cotton-medium | 6 | 0 | 2 |
| msp-kharif-groundnut | 6 | 0 | 0 |
| msp-kharif-paddy-common | 6 | 0 | 1 |
| msp-kharif-tur | 6 | 0 | 0 |
| msp-rabi-gram | 6 | 0 | 0 |
| msp-rabi-lentil | 6 | 0 | 0 |
| msp-rabi-mustard | 6 | 0 | 1 |
| msp-rabi-wheat | 6 | 0 | 0 |
| nmmss-income-ceiling | 6 | 6 | 6 |
| scss-max-deposit | 6 | 5 | 6 |
| tax-basic-exemption | 6 | 6 | 6 |
| tax-no-tax-income-limit | 6 | 4 | 6 |
| tax-standard-deduction | 6 | 4 | 5 |
| tax-top-rate-threshold | 6 | 3 | 5 |
| tds-rent-threshold | 3 | 3 | 3 |
| tds-senior-interest-threshold | 6 | 2 | 2 |
| updated-return-years | 6 | 4 | 6 |

## Date corruption in version-filtered R1

Retrieval only, 168 queries per scenario. Exploratory mask shares, seed 20261101. The same chunk mask applies across queries. Missing removes both bounds. Wrong reopens closed windows and closes open ones. Expired means at least one returned chunk originally ended before 1 November 2026. Changed compares ordered IDs to intact filtering. This does not estimate the effect on generated answers.

| Mask | Target share | Changed | Contains expired |
|---|---|---|---|
| none | 0% | 0 | 0 |
| missing | 25% | 82 | 82 |
| wrong | 25% | 152 | 94 |
| missing | 100% | 161 | 161 |
| wrong | 100% | 168 | 168 |
