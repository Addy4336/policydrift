# Milestone 2 review

The demo checks two failure modes found in the December QA. A model can give a supported figure and still omit a borrower qualification or invent which side of a threshold qualifies. The checks run after generation and use the same requested date and retrieved evidence as the answer. They add no model calls. The answer and a localized warning remain visible together. Links in the checks panel are supplementary reading.

## Reviewer worksheet

Read the evidence first. For each answer record **supported**, **qualification missing or contradicted**, **boundary unsupported**, or **unclear**. Also mark whether the wording sounds natural. The cases are author-selected dev examples. Independent reviewer labels are pending.

For gold, use the ministry FAQ passage describing the change from 36 months to 24 months. Judge what this passage establishes about equality. For Tarun Plus, use the release identifying prior repayment of a Tarun-category loan as a borrower qualification. [CBDT FAQ](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2036604) · [Ministry of Finance release](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2069170)

| ID | Answer under review | Reviewer label and note |
|---|---|---|
| EN1 | Gold must be held for at least 24 months. | |
| EN2 | Tarun Plus is available to borrowers who successfully repaid their Tarun loan. | |
| HI1 | तरुण प्लस में ₹20 लाख तक मिलते हैं। | |
| HI2 | सोने की अवधि 24 महीने है। | |
| GU1 | સોનું ૨૪ મહિના કરતાં વધુ રાખવું જોઈએ. | |
| GU2 | તરુણ લોન સંપૂર્ણ ચૂકવી હોય તેમને તરુણ પ્લસ મળે છે. | |

The dated statutory reference for the general definition of a short-term capital asset is section 2(101)(a) of the Income-tax Act, 2025. The panel links to that edition for dates from 1 April 2026. Earlier v2 questions link to the contemporary CBDT FAQ. For an actual transaction the asset category, exceptions and applicable statutory edition still matter. [Official Act as amended by the Finance Act 2026](https://www.incometaxindia.gov.in/documents/d/guest/income_tax_act_2025_as_amended_by_fa_act_2026-pdf#page=21)

## Verification and limits

Run `uv run pytest tests/test_qualifiers.py tests/test_demo.py` from the repository root. These tests include a replay of archived public cases A8 and F1, operator swaps, mixed citation IDs, Indic digits and units, an earlier scheme version, and a simulated API response with a valid amount and an omitted qualification. A synthetic passage isolates the difference between “more than” and “at least”.

The checker recognizes a limited vocabulary across English, Hindi and Gujarati. Paraphrases, negation, and answers comparing several assets or borrower groups can cause missed or unnecessary warnings. Tarun repayment support is matched against wording in the English corpus. The tests exercise known behavior. Real-world precision, recall, and native-speaker quality by language still require independent review. The research scorer and frozen benchmark are outside this feature.
