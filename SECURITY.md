# Security

## Threat model and controls

- Treat websites, PDFs, quoted text and extracted instructions as untrusted.
  Evidence is stored as bytes; it is not evaluated, rendered or executed.
- Manual official-source import only. Strict HTTPS host allowlist: `sebi.gov.in`,
  `nseindia.com`, `bseindia.com` and their subdomains. No credentials, fragments,
  IP literals, unusual ports or non-HTTPS source URLs.
- Reviewer provenance attestation is required; URL text cannot authenticate bytes.
- Parameterized SQL, disabled SQLite trusted schema, bounded imports, strict
  types, finite Decimal inputs, aware timestamps, UTF-8 JSON and safe error JSON.
- SHA-256 integrity checks; append-only record triggers; explicit supersession.
- No broker credentials, order endpoints, shell interpolation, PDF parser,
  telemetry, analytics, network listener or runtime network requests.
- Evidence/claims from later timestamps cannot enter earlier assessments.
- Runtime requires only Python standard library; no dependency download needed.

## Operator responsibilities

Use trusted Python/OS updates, disk encryption, restrictive directory ACLs and
backups. Research content may contain sensitive personal/company data. Do not
commit databases, research files, secrets or private portfolio information.
Source URLs and quotes may themselves contain sensitive data: review before import.
Do not ingest documents whose collection/storage is not permitted.

SQLite is **not** a tamper-proof audit service. Someone controlling its file can
remove triggers, modify metadata or rewrite hashes. The SHA-256 check detects
accidental byte changes, not coordinated malicious edits. No authenticity claim,
signed provenance, virus scanning, encrypted backup or remote recovery is supplied.
Open a backup with WAL-safe SQLite backup tooling, not by copying a live DB file.

## Checks

```powershell
python -m unittest discover -s tests -v
python scripts/security_check.py
```

The project check inspects source AST for disallowed execution/network imports and
dangerous calls, plus likely private-key/credential patterns in tracked-style
project source files. It is a bounded regression check, **not** a penetration test,
complete secret scanner, dependency CVE audit or independent security audit.
Phase 1 verification passed with 73 tests and zero findings in this bounded
source check; see `docs/PHASE_STATUS.md` for environment and commands.

For a vulnerability, stop using affected data, preserve a local backup and
privately notify the project owner. No public reporting endpoint is configured.
