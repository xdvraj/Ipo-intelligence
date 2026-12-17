from datetime import datetime, timezone
from decimal import Decimal, localcontext
import unittest

from ipo_intelligence.domain import (
    ValidationError, decimal_input, identifier, iso, metric_key, official_url,
    positive_integer, timestamp,
)


class DomainTests(unittest.TestCase):
    def test_timezone_normalization(self):
        self.assertEqual(iso(timestamp("2026-01-01T05:30:00+05:30")),
                         "2026-01-01T00:00:00.000000+00:00")
        self.assertEqual(timestamp("2026-01-01T00:00:00Z").tzinfo, timezone.utc)

    def test_reject_ambiguous_times(self):
        for value in ("2026-01-01", "2026-01-01T10:00:00", "bad", 0, None):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                timestamp(value)
        with self.assertRaises(ValidationError):
            iso(datetime(2026, 1, 1))

    def test_finite_decimal_strings_only(self):
        for value in (1.2, 12, True, None, "NaN", "Infinity", "1e3", "+1", " 1",
                      "1,000", "01", "0.0000000000001", "1000000000000000000.000000000001"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                decimal_input(value, "test")
        self.assertEqual(decimal_input("-0.125", "test"), Decimal("-0.125"))

    def test_decimal_bound_independent_of_global_precision(self):
        with localcontext() as context:
            context.prec = 6
            with self.assertRaises(ValidationError):
                decimal_input("1000000000000000000.000000000001", "test")

    def test_identifiers_and_gmp(self):
        self.assertEqual(identifier("issuer-123"), "issuer-123")
        for value in ("../escape", "Issuer", "a b", "a'; DROP TABLE claims;--"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                identifier(value)
        for key in ("gmp", "gmp_percent", "expected_gmp", "bad.key"):
            with self.subTest(key=key), self.assertRaises(ValidationError):
                metric_key(key)

    def test_official_urls(self):
        for url in ("https://www.sebi.gov.in/a.pdf", "https://nsearchives.nseindia.com/a",
                    "https://www.bseindia.com:443/notice?id=123"):
            self.assertEqual(official_url(url), url)
        for url in ("http://sebi.gov.in/a", "https://sebi.gov.in.evil.test/a",
                    "https://evilsebi.gov.in", "https://sebi.gov.in@evil.test/a",
                    "https://user:secret@sebi.gov.in/a", "https://sebi.gov.in:444/a",
                    "https://sebi.gov.in/a#fragment", "https://127.0.0.1/a",
                    "file:///C:/file", "https://sebi.gov.in\\@evil.test/a",
                    "https://sebi.gov.in/\na", "https://sebi.gov.in:bad/a"):
            with self.subTest(url=url), self.assertRaises(ValidationError):
                official_url(url)

    def test_integer_validation(self):
        self.assertEqual(positive_integer(10, "lot"), 10)
        for value in (True, 0, -1, 1.5, "10", 10**12 + 1):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                positive_integer(value, "lot")
