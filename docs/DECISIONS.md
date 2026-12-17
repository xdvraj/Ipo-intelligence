# Architectural decisions

## ADR-001: Phase boundary
Accepted: start with offline research skills and a deterministic local foundation.
Do not invent live integrations, alerts or investment signals to appear complete.
The empty repository has no dependencies or prior functionality to preserve.

## ADR-002: Standard library and local SQLite
Accepted: Python 3.11+, unittest, SQLite, Decimal and argparse. No runtime packages,
LLM subscription or paid data feed. SQLite BLOBs keep evidence/metadata atomic.
20 MiB/document bounds memory and excludes some large prospectuses. Defer larger
documents until streaming storage is implemented; do not silently truncate/split
original evidence without a transformation-provenance design.

## ADR-003: Conservative triage rather than scoring
Accepted: three independent horizons with OUT_OF_SCOPE, INSUFFICIENT_DATA,
AVOID and REVIEW_REQUIRED. No BUY, allocation recommendation, profit probability
or unvalidated quality score. Required metrics are checklist coverage, not a
validated financial model or a comprehensive forensic review.

## ADR-004: Point-in-time records
Accepted: publication/capture/record times, UTC-aware only. Local collection and
record time are system assigned, never supplied by the CLI. Historical imports
cannot support historical backtests until contemporaneous availability is proven
with a future versioned research policy. Corrections append and supersede explicitly.

## ADR-005: Manual provenance and narrow source allowlist
Accepted: manual imports from official SEBI/NSE/BSE domains with named attestation.
No HTTP client, scraping, access-control bypass or inferred financial extraction.
Expand issuer-hosted primary sources only through a later reviewed trust policy.

## ADR-006: Manual execution and scenario semantics
Accepted: no broker integration. Exit triggers use the first observed price meeting
the rule, not the ideal target/stop price. Observations must follow entry strictly.
Fees are user-supplied total round-trip cost assumptions, taxes excluded unless
the user includes an estimate. Compare like-for-like quantity/cost/path.
Sizing reserves that assumed cost in both cash and loss budgets. Stops are not
guarantees. Dynamic target percentages are caller-supplied, not statistically fit.

## ADR-007: Append-only, not tamper-proof
Accepted: SQLite triggers protect against accidental edits; evidence hashes are
checked for each assessment. No claim of signed integrity or trusted timestamps.
Integrity errors block assessments instead of silently omitting damaged records.

## ADR-008: Project skills
Accepted: `.opencode/skills/<id>/SKILL.md` per official V2 skills documentation,
https://opencode.ai/docs/skills (consulted during Phase 1).
Skills describe reproducible research procedures and are not standalone trained
agents. CLI remains usable without OpenCode or an LLM.

## ADR-009: Risk lifecycle deferred, explicitly conservative
Accepted for Phase 1: risk findings are immutable analyst opinions; there is no
resolution/retraction API. HIGH/BLOCK remains active instead of silently expiring.
A reviewed append-only risk-resolution workflow is a Phase 2 prerequisite before
ongoing practical research use. Do not delete a finding to change an assessment.
