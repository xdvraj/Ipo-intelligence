"""Policy v1: evidence sufficiency and analyst-risk triage, never a buy signal."""

from .domain import ClaimKind, Horizon, ValidationError, decimal_input, identifier, iso, utc_now
from .store import Store


POLICY_VERSION = "evidence-triage-v1"
# Unit contracts are deliberately narrow; no hidden currency/unit conversion.
COMMON = {
    "offer_price": ("INR/share", "positive"),
    "lot_size": ("shares", "integer"),
    "revenue": ("INR", "nonnegative_period"),
    "profit_after_tax": ("INR", "signed_period"),
    "operating_cash_flow": ("INR", "signed_period"),
    "total_debt": ("INR", "nonnegative_period"),
    "cash_and_equivalents": ("INR", "nonnegative_period"),
}
EXTRA = {
    "LISTING": {
        "subscription_total": ("x", "nonnegative_period"),
        "subscription_qib": ("x", "nonnegative_period"),
    },
    "SHORT_TERM": {
        "latest_price": ("INR/share", "positive_period"),
        "traded_volume": ("shares", "nonnegative_period"),
    },
    "LONG_TERM": {
        "diluted_eps": ("INR/share", "signed_period"),
        "peer_median_pe": ("x", "positive_period"),
    },
}


def _facts(snapshot: dict, key: str, horizon: str) -> list:
    return [
        claim for claim in snapshot["claims"]
        if claim["key"] == key and claim["kind"] == ClaimKind.FACT.value
        and claim["horizon"] in ("ALL", horizon)
    ]


def _canonical_value(claim: dict, contract: tuple) -> tuple:
    unit, rule = contract
    if claim["unit"] != unit:
        raise ValidationError("Incorrect unit")
    if rule == "category":
        return (claim["value"], unit, claim["period_end"])
    value = decimal_input(claim["value"], claim["key"])
    if "positive" in rule and value <= 0:
        raise ValidationError("Expected positive value")
    if "nonnegative" in rule and value < 0:
        raise ValidationError("Expected nonnegative value")
    if rule == "integer" and (value < 1 or value != value.to_integral_value()):
        raise ValidationError("Expected positive integer")
    if "period" in rule and not claim["period_end"]:
        raise ValidationError("A period/observation timestamp is required")
    return (value, unit, claim["period_end"])


def _resolve(snapshot, key, horizon, contract):
    claims = _facts(snapshot, key, horizon)
    if not claims:
        return None, "MISSING", []
    try:
        values = {_canonical_value(claim, contract) for claim in claims}
    except ValidationError:
        return None, "INVALID_VALUE_UNIT_OR_PERIOD", claims
    if len(values) != 1:
        return None, "CONFLICTING_FACTS", claims
    return claims[0]["value"], None, claims


def _citation(claim, documents):
    document = documents[claim["document_id"]]
    return {
        "record_id": claim["id"], "kind": claim["kind"],
        "horizon": claim["horizon"],
        **{key: claim[key] for key in ("key", "value", "unit", "period_end") if key in claim},
        "document_id": claim["document_id"], "source_url": document["source_url"],
        "source_kind": document["source_kind"], "sha256": document["sha256"],
        "published_at": document["published_at"], "captured_at": document["captured_at"],
        "recorded_at": claim["recorded_at"], "locator": claim["locator"],
        "quote": claim["quote"], "analyst": claim["analyst"],
    }


def assess(store: Store, issuer_id: str, as_of: str | None = None) -> dict:
    issuer_id = identifier(issuer_id)
    as_of = as_of or iso(utc_now())
    snapshot = store.snapshot(issuer_id, as_of)
    results = {}
    for horizon in (Horizon.LISTING, Horizon.SHORT_TERM, Horizon.LONG_TERM):
        issues, citations, facts = [], [], {}
        outside = False
        scope_ok = True
        for key, expected in (("offer_type", "COMPANY_IPO"), ("board", "MAINBOARD")):
            value, issue, claims = _resolve(snapshot, key, horizon, ("category", "category"))
            recognized = (
                {"COMPANY_IPO", "FPO", "REIT", "INVIT", "OFS"}
                if key == "offer_type" else {"MAINBOARD", "SME", "SME_EMERGE"}
            )
            if issue is None and value not in recognized:
                issue = "UNVERIFIED_SCOPE"
            citations.extend(_citation(c, snapshot["documents"]) for c in claims)
            if issue:
                issues.append({"key": key, "reason": issue})
                scope_ok = False
            else:
                facts[key] = value
                if value != expected:
                    outside = True
        for key, contract in {**COMMON, **EXTRA[horizon]}.items():
            value, issue, claims = _resolve(snapshot, key, horizon, contract)
            citations.extend(_citation(c, snapshot["documents"]) for c in claims)
            if issue:
                issues.append({"key": key, "reason": issue})
            else:
                facts[key] = value
        risks = [
            {
                "severity": row["severity"], "rationale": row["rationale"],
                "citation": _citation(row, snapshot["documents"]),
            }
            for row in snapshot["risks"] if row["horizon"] in ("ALL", horizon)
        ]
        material_risk = any(row["severity"] in ("BLOCK", "HIGH") for row in risks)
        if outside:
            status = "OUT_OF_SCOPE"
        elif material_risk:
            status = "AVOID"
        elif issues or not scope_ok:
            status = "INSUFFICIENT_DATA"
        else:
            status = "REVIEW_REQUIRED"
        results[horizon.value] = {
            "status": status, "issues": issues, "confirmed_facts": facts,
            "citations": citations, "analyst_risk_findings": risks,
        }
    return {
        "issuer_id": issuer_id, "as_of": as_of, "policy_version": POLICY_VERSION,
        "horizons": results,
        "notice": (
            "Evidence/risk triage only; not a buy recommendation or probability. "
            "Freshness, completeness, valuation and suitability require human review."
        ),
    }
