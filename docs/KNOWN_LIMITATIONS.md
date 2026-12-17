# Known limitations

- Phase 1 is evidence/risk triage only. No validated investment recommendation,
  profitability model, quality score or statistically calibrated prediction.
- No actual IPO facts, financial values or historical results ship with the project.
- No ingestion connectors, PDF/OCR extraction, peer datasets, current subscriptions,
  market prices, forensic-accounting engine or live coverage guarantees.
- Only SEBI/NSE/BSE source hosts accepted. Some official issuer-hosted audited
  reports and documents over 20 MiB cannot currently be imported.
- Provenance/quotes/units/periods require human verification; source-host checking
  does not authenticate documents or certify completeness.
- Required-field presence is not a financial audit. Three-year trends,
  restatements, related parties, contingent liabilities, auditor qualifications,
  promoter checks, dilution and use of proceeds require skilled manual review.
- Freshness windows, corporate actions, trading calendars, market microstructure
  and fiscal-period comparability are not automated. REVIEW_REQUIRED never means
  sufficiently current or suitable to invest.
- Claims do not roll forward automatically. Import a cited correction using
  `supersedes`; unresolved differing facts block the affected horizon.
- Risk findings cannot yet be superseded/resolved. HIGH/BLOCK findings remain
  active; never delete them to obtain a more favourable assessment.
- Later imports are deliberately unavailable to earlier cutoffs. Reliable
  historical point-in-time reconstruction and survivorship-controlled testing
  are not implemented.
- Scenario comparisons use supplied observations, not exchange-validated ticks,
  executable fills or backtests. No intrabar ordering is inferred. Cost assumptions
  are not an Indian tax/brokerage calculator. Stop gaps can exceed risk budgets.
- No automatic research/exit notifications, portfolio persistence, target optimiser,
  scheduler, dashboard, GMP experiment or broker execution.
- No external security audit, hosted backup, encryption, signed ledger or multi-user
  authorization. Local operator controls SQLite and its clock.
- Skills have static structure/content checks; autonomous research quality and
  runtime skill discovery in all OpenCode installations are not certified.
- Only the installed Python/Windows environment is verified in this phase; other
  supported Python versions/platforms require future CI coverage.
