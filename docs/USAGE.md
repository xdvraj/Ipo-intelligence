# CLI and data contracts

Run from the repository root. Commands emit JSON. Successful computation returns
exit code 0 (including INSUFFICIENT_DATA/AVOID); invalid inputs or corrupt evidence
return code 2 and error JSON on stderr. Argument/usage errors and `--help` use
argparse's text output.
No command executes a trade or schedules an alert.

## Evidence metadata

Create `evidence.json` using **actual** issuer/source/publication information:

```json
{
  "issuer_id": "your-issuer-id",
  "source_url": "https://www.sebi.gov.in/REPLACE-WITH-ACTUAL-DOCUMENT-PATH",
  "source_kind": "RHP",
  "title": "REPLACE WITH ACTUAL DOCUMENT TITLE",
  "published_at": "2026-01-01T00:00:00+05:30",
  "reviewer": "REPLACE WITH REVIEWER",
  "provenance_attested": true
}
```

This is a **format template**, not a citation or real document. The date is a
placeholder; do not use it without source verification. Allowed kinds: RHP,
SEBI_FILING, AUDITED_FINANCIALS, EXCHANGE_NOTICE. File content 1 byte–20 MiB.
Only official SEBI/NSE/BSE HTTPS hosts/subdomains are accepted. A human must verify
that the bytes genuinely came from that URL. PDF content is not extracted.

## Claim

```json
{
  "issuer_id": "your-issuer-id",
  "key": "board",
  "value": "MAINBOARD",
  "unit": "category",
  "kind": "FACT",
  "horizon": "ALL",
  "document_id": "REPLACE_WITH_RETURNED_DOCUMENT_ID",
  "locator": "REPLACE WITH ACTUAL PAGE AND SECTION",
  "quote": "REPLACE WITH EXACT SUPPORTING SOURCE TEXT",
  "analyst": "REPLACE WITH REVIEWER"
}
```

Kinds: FACT, ANALYST_OPINION, ASSUMPTION, STATISTICAL_PREDICTION. The foundation
does not produce predictions. Horizons: ALL, LISTING, SHORT_TERM, LONG_TERM.
Only FACT meets required checks. Key `offer_type` expects `COMPANY_IPO`; `board`
expects `MAINBOARD`, both unit `category`. Never record scope as confirmed if
the source does not establish it.

All horizons require the following coverage; this is **not a full review**:

| Key | Unit | Contract |
| --- | --- | --- |
| offer_price | INR/share | positive |
| lot_size | shares | positive integral decimal string |
| revenue | INR | nonnegative, period required |
| profit_after_tax | INR | signed, period required |
| operating_cash_flow | INR | signed, period required |
| total_debt | INR | nonnegative, period required |
| cash_and_equivalents | INR | nonnegative, period required |
| subscription_total, subscription_qib | x | LISTING: nonnegative, observation time required |
| latest_price | INR/share | SHORT_TERM: positive, observation time required |
| traded_volume | shares | SHORT_TERM: nonnegative, observation time required |
| diluted_eps | INR/share | LONG_TERM: signed, period required |
| peer_median_pe | x | LONG_TERM: positive, period required |

Numeric `value` must be a decimal **string** such as `"123.45"`; convert lakh/crore
to INR deterministically and cite operands. No automatic unit conversion. Set
`"period_end": "2026-03-31T23:59:59+05:30"` to the **actual** financial period end
or snapshot time. A FACT's period/observation cannot follow its source publication.
Publication/capture/record times control availability separately.

To correct/roll forward a key, append a claim with `"supersedes": "PRIOR_CLAIM_ID"`.
Issuer, key, horizon and kind must match. Conflicting active values, units or
periods block the required key. There is no silent newest-period selection.
Source quotes are human checked, not machine-authenticated. GMP keys rejected.

## Analyst risk

```json
{
  "issuer_id": "your-issuer-id",
  "severity": "HIGH",
  "horizon": "ALL",
  "rationale": "REPLACE WITH SUPPORTED ANALYST INTERPRETATION AND UNCERTAINTY",
  "document_id": "REPLACE_WITH_RETURNED_DOCUMENT_ID",
  "locator": "REPLACE WITH ACTUAL PAGE AND SECTION",
  "quote": "REPLACE WITH EXACT SUPPORTING TEXT",
  "analyst": "REPLACE WITH REVIEWER"
}
```

Severity: BLOCK, HIGH, MEDIUM, LOW. Risk findings are always ANALYST_OPINION,
not automated legal/fraud conclusions. HIGH/BLOCK yields AVOID even if fields
are missing. Confirmed out-of-scope offers remain OUT_OF_SCOPE.
Risk resolution/retraction is not yet implemented; findings remain active.

## Assessment

```powershell
python -m ipo_intelligence assess --issuer your-issuer-id
python -m ipo_intelligence assess --issuer your-issuer-id --as-of "2026-06-01T10:00:00+05:30"
```

A cutoff excludes later publication, collection and recording, including later
corrections and risks. No future cutoff. Historical documents imported today
cannot establish what this ledger knew last year. Hash/integrity failure returns
ERROR and no partial assessment. REVIEW_REQUIRED is never approval to invest.

## Synthetic calculation examples — not financial facts or recommendations

Save `examples/sizing.synthetic.json` and `examples/exits.synthetic.json` as provided:

```powershell
python -m ipo_intelligence size --input examples/sizing.synthetic.json
python -m ipo_intelligence compare-exits --input examples/exits.synthetic.json
```

These commands need no database. Fixed total cost is a user assumption, not an
automatic tax/fee estimate. Sizing reserves it in both cash and loss budgets.
Fractions are decimal strings (`"0.10"` means 10%). Target fractions are caller
inputs (up to 10); stops/trailing fractions must be strictly between 0 and 1.
Quantity/lot_size JSON values are positive integers.

Observation contract: strictly ordered `{ "at": "aware ISO-8601", "price": "decimal" }`
records, each after entry. Times need not be real market sessions because this is
a supplied-price scenario tool, not an exchange backtest. The caller defines the
evaluation window; END_OF_WINDOW does not imply any exchange closing auction.
FIRST_OBSERVATION does not imply the actual listing-open price.
Prices at gaps are used as observed, not idealized trigger levels. Sparse
observations can miss events; taxes, liquidity, intrabar paths and actual fills
are not inferred. Never optimize on the same outcomes used for evaluation.
