"""Strict shared inputs; external text is data, never instructions."""

from datetime import datetime, timezone
from decimal import Decimal
from enum import StrEnum
import re
from urllib.parse import urlsplit


class ValidationError(ValueError):
    """A safe, actionable input or integrity error."""


class Horizon(StrEnum):
    ALL = "ALL"
    LISTING = "LISTING"
    SHORT_TERM = "SHORT_TERM"
    LONG_TERM = "LONG_TERM"


class ClaimKind(StrEnum):
    FACT = "FACT"
    ANALYST_OPINION = "ANALYST_OPINION"
    ASSUMPTION = "ASSUMPTION"
    STATISTICAL_PREDICTION = "STATISTICAL_PREDICTION"


SOURCE_KINDS = {"SEBI_FILING", "RHP", "AUDITED_FINANCIALS", "EXCHANGE_NOTICE"}
OFFICIAL_HOSTS = ("sebi.gov.in", "nseindia.com", "bseindia.com")
MAX_DOCUMENT_BYTES = 20 * 1024 * 1024


def text(value: object, name: str, maximum: int = 1000) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValidationError(f"{name} must be nonempty text (max {maximum} characters)")
    if "\x00" in value:
        raise ValidationError(f"{name} cannot contain NUL")
    return value


def identifier(value: object, name: str = "issuer_id") -> str:
    value = text(value, name, 80)
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", value):
        raise ValidationError(f"{name} must be a lowercase ASCII identifier")
    return value


def metric_key(value: object) -> str:
    value = text(value, "key", 64)
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", value):
        raise ValidationError("key must be lowercase ASCII snake_case")
    if "gmp" in value:
        raise ValidationError("GMP factors are not supported in Phase 1")
    return value


def enum_value(enum_type, value: object) -> str:
    try:
        return enum_type(value).value
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"Invalid {enum_type.__name__}") from exc


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def timestamp(value: object, name: str = "timestamp") -> datetime:
    if not isinstance(value, str):
        raise ValidationError(f"{name} must be a timezone-aware ISO-8601 string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("missing timezone")
        return parsed.astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise ValidationError(f"{name} must be a timezone-aware ISO-8601 string") from exc


def iso(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValidationError("Naive datetimes are not permitted")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")


def decimal_input(value: object, name: str) -> Decimal:
    # Do not accept floats, exponent notation, NaN, Infinity or unbounded numbers.
    if not isinstance(value, str) or not re.fullmatch(
        r"-?(?:0|[1-9][0-9]{0,18})(?:\.[0-9]{1,12})?", value
    ):
        raise ValidationError(f"{name} must be a finite decimal string (up to 12 decimals)")
    result = Decimal(value)
    if result.copy_abs() > Decimal("1000000000000000000"):
        raise ValidationError(f"{name} is outside the supported range")
    return result


def positive_integer(value: object, name: str) -> int:
    if type(value) is not int or value < 1 or value > 10**12:
        raise ValidationError(f"{name} must be an integer in [1, 1000000000000]")
    return value


def official_url(value: object) -> str:
    value = text(value, "source_url", 2048)
    if any(char.isspace() or ord(char) < 32 for char in value) or "\\" in value:
        raise ValidationError("source_url contains unsafe characters")
    try:
        parts = urlsplit(value)
        host = (parts.hostname or "").lower()
        valid = (
            parts.scheme == "https"
            and parts.username is None
            and parts.password is None
            and parts.port in (None, 443)
            and not parts.fragment
            and any(host == base or host.endswith("." + base) for base in OFFICIAL_HOSTS)
        )
    except ValueError as exc:
        raise ValidationError("Invalid source_url") from exc
    if not valid:
        raise ValidationError("source_url must use an allowed official HTTPS hostname")
    return value
