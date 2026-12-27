# Reviewing PM SVANidhi changes

Run `uv run python -m scripts.policy_update replay` from the repository root. This uses the archived English Cabinet releases [1881759](https://www.pib.gov.in/PressReleasePage.aspx?PRID=1881759) and [2161157](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2161157). It stages the ₹20,000 to ₹25,000 second-loan change, simulates approval twice in a temporary directory and discards it. Inspect dates [before](/compare/pm-svanidhi?date=2025-08-26) and [after](/compare/pm-svanidhi?date=2025-08-27) in the running app. The dates represent approvals and remain provisional.

## Adding a later English PIB release

1. Capture and register the official release under a new pm-svanidhi version using [the source register](../data/SOURCES.md) and raw manifest. Keep previous snapshots immutable. Only a human reviewer can establish the intended loan tranche, scope and date. There is no crawler.
2. Run `uv run python -m scripts.policy_update stage PRID YYYY-MM-DD AMOUNT "exact second loan quote including ₹ amount"`. Use whole rupees for AMOUNT. The CLI checks both source digests and saves a packet under .cache. It includes the previous snapshot reference, both passages, proposed boundary and a content ID.
3. Compare the packet with both official links. Reject an ambiguous change by leaving it unpublished. After review run `uv run python -m scripts.policy_update publish PACKET_PATH REVIEWER FULL_ID`. Use a public reviewer handle. The CLI recomputes the proposal, closes the preceding interval and atomically replaces the comparison JSON. Repeat approval is a no-op. Git review supplies identity and audit history. The local reviewer string alone does not authenticate anyone.
4. Run `uv run pytest tests/test_comparison.py tests/test_policy_update.py` and review the diff before merging. CI reconstructs appended versions from the archived releases. A stale .lock after a crash requires checking for active writers before removal.

This pilot updates the comparison page on the next build. The research corpus, live answer index and experiment split have separate release processes. Do not represent a comparison update as an index refresh.
