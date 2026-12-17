from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest

from ipo_intelligence.cli import load_object, main
from ipo_intelligence.domain import ValidationError
from scripts.security_check import inspect_source, run


ROOT = Path(__file__).resolve().parents[1]


class CLITests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.db = self.root / "research.sqlite3"
        self.input = self.root / "input.json"

    def tearDown(self):
        self.temporary.cleanup()

    def invoke(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(["--db", str(self.db), *args])
        return code, stdout.getvalue(), stderr.getvalue()

    def test_initialize_assess_verify_roundtrip(self):
        self.assertEqual(self.invoke("init")[0], 0)
        code, output, errors = self.invoke("assess", "--issuer", "synthetic-issuer")
        self.assertEqual(code, 0)
        self.assertEqual(errors, "")
        report = json.loads(output)
        self.assertTrue(all(item["status"] == "INSUFFICIENT_DATA"
                            for item in report["horizons"].values()))
        self.assertEqual(json.loads(self.invoke("verify")[1])["documents_verified"], 0)

    def test_missing_database_safe_error_and_no_creation(self):
        code, output, errors = self.invoke("verify")
        self.assertEqual(code, 2)
        self.assertEqual(output, "")
        self.assertEqual(json.loads(errors)["status"], "ERROR")
        self.assertFalse(self.db.exists())

    def test_cli_calculations_need_no_database(self):
        for command, example in (("size", "sizing"), ("compare-exits", "exits")):
            with self.subTest(command=command):
                code, output, errors = self.invoke(
                    command, "--input", str(ROOT / f"examples/{example}.synthetic.json")
                )
                self.assertEqual(code, 0)
                self.assertEqual(json.loads(output)["classification"], "ASSUMPTION_SCENARIO")
                self.assertEqual(errors, "")
                self.assertFalse(self.db.exists())

    def test_reject_duplicate_json_and_nonfinite_constants(self):
        for content in ('{"x": 1, "x": 2}', '{"x": NaN}', '{"x": Infinity}', '[]'):
            self.input.write_text(content, encoding="utf-8")
            with self.subTest(content=content), self.assertRaises(ValidationError):
                load_object(self.input)

    def test_nested_duplicate_rejected(self):
        self.input.write_text('{"x": {"a": 1, "a": 2}}', encoding="utf-8")
        with self.assertRaises(ValidationError):
            load_object(self.input)

    def test_duplicate_key_error_does_not_echo_sensitive_input(self):
        self.input.write_text('{"private-example": 1, "private-example": 2}', encoding="utf-8")
        code, _, errors = self.invoke("size", "--input", str(self.input))
        self.assertEqual(code, 2)
        self.assertNotIn("private-example", errors)

    def test_cli_malformed_json_missing_fields_and_unknown_fields(self):
        for content in ('{', '{}', '{"unknown": "secret"}'):
            self.input.write_text(content, encoding="utf-8")
            code, output, errors = self.invoke("size", "--input", str(self.input))
            self.assertEqual(code, 2)
            self.assertEqual(output, "")
            self.assertNotIn("secret", errors)
            self.assertNotIn("Traceback", errors)
            self.assertEqual(json.loads(errors)["status"], "ERROR")

    def test_invalid_utf8_safe_error(self):
        self.input.write_bytes(b"\xff\xfe")
        code, _, errors = self.invoke("size", "--input", str(self.input))
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(errors)["error"], "Invalid input encoding or JSON")

    def test_invalid_source_is_not_fetched(self):
        self.invoke("init")
        self.input.write_text(json.dumps({
            "issuer_id": "test", "source_url": "https://127.0.0.1/private",
            "source_kind": "RHP", "title": "test", "published_at": "2020-01-01T00:00:00Z",
            "reviewer": "test", "provenance_attested": True,
        }))
        code, _, errors = self.invoke(
            "import-evidence", "--file", str(self.root / "absent.pdf"),
            "--metadata", str(self.input)
        )
        self.assertEqual(code, 2)
        self.assertIn("official HTTPS", errors)

    def test_import_claim_risk_assessment_end_to_end(self):
        self.invoke("init")
        document = self.root / "synthetic.txt"
        document.write_text("SYNTHETIC UNIT TEST, NOT FINANCIAL EVIDENCE.")
        self.input.write_text(json.dumps({
            "issuer_id": "test", "source_url": "https://sebi.gov.in/synthetic-test",
            "source_kind": "RHP", "title": "SYNTHETIC TEST",
            "published_at": "2020-01-01T00:00:00Z",
            "reviewer": "test reviewer", "provenance_attested": True,
        }))
        code, output, _ = self.invoke(
            "import-evidence", "--file", str(document), "--metadata", str(self.input)
        )
        self.assertEqual(code, 0)
        document_id = json.loads(output)["id"]
        citation = dict(
            issuer_id="test", document_id=document_id, locator="synthetic section",
            quote="SYNTHETIC UNIT TEST", analyst="test analyst",
        )
        self.input.write_text(json.dumps({
            **citation, "key": "board", "value": "MAINBOARD", "unit": "category", "kind": "FACT",
        }))
        self.assertEqual(self.invoke("add-claim", "--input", str(self.input))[0], 0)
        self.input.write_text(json.dumps({
            **citation, "severity": "HIGH", "rationale": "Synthetic test risk opinion",
        }))
        self.assertEqual(self.invoke("add-risk", "--input", str(self.input))[0], 0)
        code, output, _ = self.invoke("assess", "--issuer", "test")
        self.assertEqual(code, 0)
        self.assertTrue(all(row["status"] == "AVOID"
                            for row in json.loads(output)["horizons"].values()))


class SecurityAndSkillTests(unittest.TestCase):
    def test_security_baseline(self):
        report = run(ROOT)
        self.assertEqual(report["status"], "PASS", report["findings"])
        self.assertGreaterEqual(report["runtime_sources_checked"], 8)

    def test_security_checker_detects_basic_regressions(self):
        for source in ("import socket", "import urllib.request", "from urllib import request",
                       "eval('1+1')",
                       "from subprocess import run", "__import__('socket')"):
            with self.subTest(source=source):
                self.assertTrue(inspect_source(source, "synthetic"))
        self.assertFalse(inspect_source("from urllib.parse import urlsplit", "safe"))

    def test_three_skills_have_frontmatter_and_existing_reference_paths(self):
        skills = list((ROOT / ".opencode/skills").glob("*/SKILL.md"))
        self.assertEqual(len(skills), 3)
        for path in skills:
            content = path.read_text(encoding="utf-8")
            with self.subTest(path=path):
                self.assertTrue(content.startswith("---\nname:"))
                self.assertIn("\ndescription:", content)
                self.assertIn("../../../AGENTS.md", content)
                self.assertTrue((path.parent / "../../../AGENTS.md").resolve().is_file())
                self.assertIn("../../../docs/KNOWN_LIMITATIONS.md", content)

    def test_required_governance_documents_exist(self):
        for path in ("AGENTS.md", "README.md", "ROADMAP.md", "CHANGELOG.md",
                     "ARCHITECTURE.md", "SECURITY.md", "docs/DECISIONS.md",
                     "docs/KNOWN_LIMITATIONS.md", "docs/PHASE_STATUS.md"):
            with self.subTest(path=path):
                self.assertGreater(len((ROOT / path).read_text(encoding="utf-8")), 100)
