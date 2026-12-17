# Roadmap

Each phase requires inspection, a plan, implementation, verification and a report.
No next phase starts automatically. Status authority: `docs/PHASE_STATUS.md`.

1. **Local foundation / skills — verified**: evidence ledger, point-in-time triage, conservative
   calculation tools, offline CLI, tests and operating policies.
2. **Official-source research pipeline — not started**: permitted SEBI/exchange discovery,
   manual fallback, versioned ingestion, PDF extraction with page provenance,
   issuer identity resolution, review queues, accounting/valuation research,
   larger-document storage and append-only risk resolutions.
   Expand primary sources to reviewed issuer-hosted audited reports.
3. **Historical research dataset**: coverage inventory with reliable earliest
   dates by field/source, delisted/withdrawn/failed offers, corporate actions,
   subscription snapshots, trading calendars, fees and liquidity. No arbitrary
   historical start date or claim of complete coverage.
4. **Validated decision research**: horizon-specific conservative policies,
   forensic-accounting risk overrides, peer valuation, walk-forward tests,
   embargoed/time-separated evaluation, calibration only where supported,
   transaction costs, uncertainty and reproducible benchmark comparisons.
   Consider GMP only in an isolated approved experiment after baseline validation.
5. **Notifications / portfolio monitoring**: locally scheduled research reminders
   and exit alerts, freshness checks, delivery audit, deduplication and manual
   acknowledgement. No broker orders; alerts cannot guarantee executable exits.
6. **Local dashboard**: evidence navigation, comparisons, capital/position inputs,
   transparent dynamic targets, uncertainty and review/alert workflows.

Core workflow must remain usable without additional paid services. Agent/model
use can have separate provider costs; deterministic CLI does not require an LLM.
