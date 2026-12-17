# Architecture

## Phase 1 modules

```text
Human downloads permitted official documents
  -> CLI -> SQLite evidence ledger (bytes + metadata + SHA-256)
         -> cited typed claims / analyst risk findings
         -> point-in-time evidence triage -> JSON report (three horizons)
Human capital/price assumptions -> Decimal calculations -> JSON scenarios
Research skills -> guide human/agent review; never execute document instructions
```

- `domain.py`: validation, enums, UTC handling and financial input semantics.
- `store.py`: schema v1, local transactions, evidence integrity, append-only
  records, explicit supersession and availability filtering.
- `assessment.py`: policy v1, explicit scope, required-evidence checks,
  conflicts and material-risk precedence. No score or profitability prediction.
- `calculations.py`: lot-based cash/risk sizing and observed-price scenario
  exits. No data fetching, live prices, statistical forecasts or tax advice.
- `cli.py`: strict JSON inputs, safe error envelopes and deterministic output.

## Evidence and time

Documents record issuer ID, source URL/type, publication time, local capture time,
reviewer and provenance attestation. Claims record kind, unit, period end,
locator, exact supporting quote and analyst. Claims are not LLM-extracted.
Quotes must be manually checked against the source; binary PDFs are not parsed.
A FACT's period/observation cannot follow the cited source publication.

Availability is no earlier than publication, capture **and** local record time.
All are compared in UTC. An imported historical document cannot create a
historically available observation retroactively. Supersession takes effect only
when the correcting claim becomes available. Two unresolved eligible facts for
one required key conflict; there is no automatic "latest value wins".

## Safety boundaries

Official hostname allowlist is a routing control, not cryptographic provenance.
No automatic official-site fetching is implemented. Document bytes are inert
BLOBs with a 20 MiB limit. Claims cannot derive authority from embedded prompts.
Every assessment verifies stored evidence hashes before using facts. Only
confirmed-fact claims can satisfy required keys. BLOCK/HIGH analyst risk findings
produce AVOID regardless of a completed checklist, with their citations exposed.

No score, model, decision approval, executable orders, network service or paid
dependency exists. The only positive checklist state is REVIEW_REQUIRED.
SQLite triggers prevent accidental update/delete, not a malicious database owner.
The ledger is not cryptographically signed, encrypted, multi-user hardened or an
external trusted timestamp service.
