# IPO Intelligence

Repository: [xdvraj/Ipo-intelligence](https://github.com/xdvraj/Ipo-intelligence).

Local-first, evidence-driven research support for Indian Mainboard company IPOs.
**Phase 1 foundation only. Not an investment recommendation or trading system.**
Verified: 73 tests and bounded security checks on Python 3.14.6 / Windows.

## Quick start (Python 3.11+)

No runtime dependencies, account, API key or package installation are needed.
Run from this directory:

```powershell
python -m ipo_intelligence --help
python -m ipo_intelligence init
python -m ipo_intelligence assess --issuer example-issuer
python -m unittest discover -s tests -v
python scripts/security_check.py
```

An empty assessment returns `INSUFFICIENT_DATA` separately for listing gains,
short-term opportunities and long-term investment. It does not invent evidence.
The default local database is `data/research.sqlite3`; choose another with the
global `--db` option **before** the command.

## Manual evidence workflow

1. Download a permitted official SEBI, NSE or BSE document manually. Never defeat
   a CAPTCHA or access restriction.
2. Import its exact bytes and metadata; save the returned document ID:

```powershell
python -m ipo_intelligence import-evidence --file "C:\Research\offer.pdf" --metadata "evidence.json"
python -m ipo_intelligence add-claim --input "claim.json"
python -m ipo_intelligence add-risk --input "risk.json"
python -m ipo_intelligence verify
python -m ipo_intelligence assess --issuer example-issuer
```

Metadata/claim/risk JSON formats and scenario commands: [docs/USAGE.md](docs/USAGE.md).
Local files are not parsed or executed. A source-domain check is **not** proof
that a document is authentic: a named human reviewer must attest the provenance.
Every material stored claim has a citation locator, quote and attribution.

## Implemented boundary

- SQLite evidence bytes, SHA-256 checks, append-only claims and risk findings.
- Point-in-time eligibility, explicit claim corrections and conflict detection.
- Mainboard/company scope checks and horizon-separated evidence/risk triage.
- Decimal-based lot sizing and four observed-price exit-scenario comparisons.
- Three project research skills under `.opencode/skills/`.
- Offline CLI, tests and security checks.

There is deliberately **no positive buy signal, quality score, trained model,
automatic collection, notification scheduler, dashboard or broker integration**.
`REVIEW_REQUIRED` means evidence checklist passed, not that an investment is safe.
Fees are user assumptions; taxes and actual fills are not inferred. Stop losses
can fail to protect capital during gaps, illiquidity and trading restrictions.

## Documentation

- [Roadmap](ROADMAP.md), [architecture](ARCHITECTURE.md), [security](SECURITY.md)
- [decisions](docs/DECISIONS.md), [limitations](docs/KNOWN_LIMITATIONS.md)
- [phase status and verification](docs/PHASE_STATUS.md), [changelog](CHANGELOG.md)

The empty local ledger has been initialized; it contains no actual or synthetic
IPO evidence. Phase 2 has not started.

Raw research and local databases are excluded from version control. Backups and
OS access controls remain the operator's responsibility.
