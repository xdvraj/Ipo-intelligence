# Phase status

## Phase 1 — local foundation

Status: **implemented and verified within the foundation scope** on 2026-12-17.
No investment decision model or production readiness is claimed.

Initial inspection: `D:\IpoIntelligence` was empty, was not a Git repository, and
had no AGENTS.md, previous reports, code, dependencies or functionality.
Verified environment: Python 3.14.6, SQLite 3.50.4, Windows 11
(Windows-11-10.0.26300-SP0). Other Python/OS combinations are not yet tested.

Plan:
1. Establish project instructions, architecture, phase boundaries and threat model.
2. Implement append-only evidence, cited claims, risk overrides and point-in-time
   triage for three horizons.
3. Implement deterministic sizing/observed-price exit scenarios and JSON CLI.
4. Add research skills, offline tests, bounded security checks and usage docs.
5. Run verification, record results/limitations and stop before Phase 2.

### Completed and verified

| Capability | Verification |
| --- | --- |
| Manual official-host document import, provenance attestation and SHA-256 | Import/hash, bad-source, future-publication and size-limit tests |
| Local SQLite schema v1 and append-only evidence/claims/risks | Idempotent init, immutable tables and invalid-schema preservation tests |
| Typed cited claims, issuer binding and explicit corrections | Required citations, kind separation, conflicts, units/periods and supersession tests |
| Point-in-time knowledge boundaries | Later imports, claims, corrections and risks excluded from earlier cutoffs |
| Three independent Mainboard/company evidence triage results | Missing/complete/horizon/scope tests; REVIEW_REQUIRED is never BUY |
| Cited material-risk overrides | HIGH/BLOCK override complete or missing checklists; scoped risks remain separate |
| Decimal lot sizing with variable capital and explicit budgets/costs | Exact synthetic cases and 45 capital/lot/cost invariant combinations |
| Four observed-price exit scenarios, configurable targets | Target/stop, trailing, gap, ordering, costs and precision tests |
| Strict offline JSON CLI and safe error handling | End-to-end synthetic import/claim/risk/assessment and malformed-input tests |
| Three research skills | Frontmatter/reference tests; skills also advertised by this OpenCode session |
| Maintained operating/architecture/security documentation | Required-document existence checks and manual review |

No factual IPO research was performed. Synthetic fixtures are explicitly labelled
and are never stored in the default research ledger.

### Commands actually run and results

```powershell
python -m unittest discover -s tests -v
# 73 tests, OK; final verbose run completed in 3.410 seconds

python scripts/security_check.py
# PASS: 8 runtime source files, 28 project text files, zero findings

python -m compileall -q ipo_intelligence scripts tests
# Exit 0

python -m ipo_intelligence --help
# Exit 0; command help displayed

python -m ipo_intelligence init
# INITIALIZED, schema 1, zero documents

python -m ipo_intelligence verify
# OK, zero documents

python -m ipo_intelligence assess --issuer example-issuer
# INSUFFICIENT_DATA independently for LISTING, SHORT_TERM and LONG_TERM

python -m ipo_intelligence size --input examples/sizing.synthetic.json
python -m ipo_intelligence compare-exits --input examples/exits.synthetic.json
# Both exit 0; explicit ASSUMPTION_SCENARIO output
```

Tests used temporary directories; the final runs set TEMP to the harness-approved
`C:\Users\VRAJ\AppData\Local\Temp\opencode`.
Initial test failures were fixed: a SQLite test connection required explicit
closing on Windows, and repeated scope fixtures needed explicit supersession
instead of accumulating conflicting facts. No failing tests remain.

Security checks are bounded source regressions, not an external security audit,
CVE scan or proof against malicious database owners. No runtime third-party
dependency was added. Optional package building/installing was not tested.
No test-suite line/branch coverage percentage is claimed.

### Files created

All files are new; no prior files/user changes existed.

- Root: `AGENTS.md`, `README.md`, `ROADMAP.md`, `CHANGELOG.md`,
  `ARCHITECTURE.md`, `SECURITY.md`, `.gitignore`, `pyproject.toml`.
- Documentation: `docs/DECISIONS.md`, `docs/KNOWN_LIMITATIONS.md`,
  `docs/PHASE_STATUS.md`, `docs/USAGE.md`.
- Runtime: `ipo_intelligence/__init__.py`, `__main__.py`, `domain.py`, `store.py`,
  `assessment.py`, `calculations.py`, `cli.py`.
- Skills:
  `.opencode/skills/ipo-evidence-research/SKILL.md`,
  `.opencode/skills/ipo-forensic-review/SKILL.md`,
  `.opencode/skills/ipo-exit-scenarios/SKILL.md`.
- Tests: `tests/test_domain.py`, `tests/test_store_assessment.py`,
  `tests/test_calculations.py`, `tests/test_cli_security_skills.py`.
- Security check: `scripts/security_check.py`.
- Synthetic examples: `examples/sizing.synthetic.json`,
  `examples/exits.synthetic.json`.
- Generated local artifacts (ignored): empty `data/research.sqlite3` and Python
  `__pycache__` bytecode. At the initial Phase 1 handoff, Git had not been
  initialized and no commit had been made.

### Repository setup follow-up

The user supplied `https://github.com/xdvraj/Ipo-intelligence.git` and explicitly
approved connecting and pushing Phase 1. Read-only inspection confirmed the
remote had no refs before setup. Local Git was initialized on `main` with this
URL as `origin`; repository metadata was added to README and pyproject.toml.
The approved publication includes source, skills, tests and documentation only,
not local databases, raw research or generated bytecode. The agent handoff records
the resulting commit/push verification. This is repository setup, not Phase 2.

### Known limitations and next-phase readiness

See `docs/KNOWN_LIMITATIONS.md` for the full list. In particular:

- No official connectors/PDF extraction, actual historical dataset, survivorship-
  controlled backtest, statistical prediction or investment recommendation.
- No automatic research/exit notifications, live prices, dashboard or broker orders.
- Dynamic targets are explicit scenario parameters, not an adaptive trained policy.
- Official-source provenance, quotes, accounting scope and freshness need humans.
- Only SEBI/NSE/BSE hosts and files up to 20 MiB; no issuer-host trust registry.
- Risk findings cannot yet be resolved; no tax/fill/liquidity model or signed ledger.
- Skills are registered instructions, not verified autonomous financial analysts.

The foundation is ready for **planning/review of Phase 2**, not real-money reliance.
Phase 2 should start with permitted-source discovery, transformation provenance,
larger-document handling, human review workflow and append-only risk resolution.
Keep issuer identity, data licensing, freshness and historical availability explicit.
**Stopped after Phase 1. Phase 2 has not been started.**

## Later phases

Phases 2–6: not started. See `ROADMAP.md`.
