"""Append-only SQLite evidence ledger. No network access or document execution."""

import hashlib
from pathlib import Path
import sqlite3
from uuid import uuid4

from .domain import (
    ClaimKind, Horizon, MAX_DOCUMENT_BYTES, SOURCE_KINDS, ValidationError,
    enum_value, identifier, iso, metric_key, official_url, text, timestamp, utc_now,
)


SCHEMA_VERSION = "1"
SCHEMA = """
CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
INSERT INTO metadata VALUES ('schema_version', '1');
CREATE TABLE documents (
    id TEXT PRIMARY KEY, issuer_id TEXT NOT NULL,
    source_url TEXT NOT NULL, source_kind TEXT NOT NULL, title TEXT NOT NULL,
    published_at TEXT NOT NULL, captured_at TEXT NOT NULL, recorded_at TEXT NOT NULL,
    reviewer TEXT NOT NULL, provenance_attested INTEGER NOT NULL CHECK(provenance_attested=1),
    sha256 TEXT NOT NULL, content BLOB NOT NULL
);
CREATE TABLE claims (
    id TEXT PRIMARY KEY, issuer_id TEXT NOT NULL, key TEXT NOT NULL,
    value TEXT NOT NULL, unit TEXT NOT NULL, kind TEXT NOT NULL,
    horizon TEXT NOT NULL, period_end TEXT,
    document_id TEXT NOT NULL REFERENCES documents(id),
    locator TEXT NOT NULL, quote TEXT NOT NULL, analyst TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    supersedes TEXT REFERENCES claims(id)
);
CREATE TABLE risks (
    id TEXT PRIMARY KEY, issuer_id TEXT NOT NULL, horizon TEXT NOT NULL,
    severity TEXT NOT NULL CHECK(severity IN ('BLOCK','HIGH','MEDIUM','LOW')),
    rationale TEXT NOT NULL,
    document_id TEXT NOT NULL REFERENCES documents(id),
    locator TEXT NOT NULL, quote TEXT NOT NULL, analyst TEXT NOT NULL,
    kind TEXT NOT NULL CHECK(kind='ANALYST_OPINION'),
    recorded_at TEXT NOT NULL
);
CREATE INDEX documents_issuer ON documents(issuer_id);
CREATE INDEX claims_issuer ON claims(issuer_id, key);
CREATE INDEX risks_issuer ON risks(issuer_id);
"""


class Store:
    def __init__(self, path: str | Path, *, create: bool = False):
        self.path = Path(path)
        if not create and not self.path.is_file():
            raise ValidationError("Database does not exist; run init first")
        if create:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path)
        self.connection.row_factory = sqlite3.Row
        try:
            self.connection.execute("PRAGMA foreign_keys=ON")
            self.connection.execute("PRAGMA trusted_schema=OFF")
            tables = self.connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
            if not tables and create:
                with self.connection:
                    self.connection.executescript("BEGIN;\n" + SCHEMA)
                    for table in ("metadata", "documents", "claims", "risks"):
                        # Identifiers are fixed constants, never user data.
                        for operation in ("UPDATE", "DELETE"):
                            self.connection.execute(
                                f"CREATE TRIGGER immutable_{table}_{operation.lower()} "
                                f"BEFORE {operation} ON {table} BEGIN "
                                "SELECT RAISE(ABORT, 'append-only ledger'); END"
                            )
            version = self.connection.execute(
                "SELECT value FROM metadata WHERE key='schema_version'"
            ).fetchone()
            if version is None or version["value"] != SCHEMA_VERSION:
                raise ValidationError("Unsupported database schema; no migration attempted")
        except Exception:
            self.connection.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.connection.close()

    def import_document(
        self, file: str | Path, *, issuer_id: str, source_url: str,
        source_kind: str, title: str, published_at: str, reviewer: str,
        provenance_attested: bool,
    ) -> dict:
        issuer_id = identifier(issuer_id)
        source_url = official_url(source_url)
        if source_kind not in SOURCE_KINDS:
            raise ValidationError("Unsupported source_kind")
        title = text(title, "title")
        reviewer = text(reviewer, "reviewer", 200)
        if provenance_attested is not True:
            raise ValidationError("A human must attest document provenance")
        now = utc_now()
        publication = timestamp(published_at, "published_at")
        if publication > now:
            raise ValidationError("Publication cannot be in the future")
        # Bounded read even if the file grows between stat and read.
        with Path(file).open("rb") as stream:
            content = stream.read(MAX_DOCUMENT_BYTES + 1)
        if not content or len(content) > MAX_DOCUMENT_BYTES:
            raise ValidationError("Document must contain 1 byte to 20 MiB")
        result = {
            "id": uuid4().hex, "issuer_id": issuer_id, "source_url": source_url,
            "source_kind": source_kind, "title": title,
            "published_at": iso(publication), "captured_at": iso(now),
            "recorded_at": iso(now), "reviewer": reviewer, "provenance_attested": 1,
            "sha256": hashlib.sha256(content).hexdigest(),
        }
        with self.connection:
            self.connection.execute(
                """INSERT INTO documents VALUES
                (:id,:issuer_id,:source_url,:source_kind,:title,:published_at,
                 :captured_at,:recorded_at,:reviewer,:provenance_attested,:sha256,:content)""",
                {**result, "content": content},
            )
        return {**result, "byte_count": len(content)}

    def _citation(self, issuer_id, document_id, locator, quote, analyst):
        issuer_id = identifier(issuer_id)
        document_id = text(document_id, "document_id", 32)
        document = self.connection.execute(
            "SELECT issuer_id, sha256, content FROM documents WHERE id=?", (document_id,)
        ).fetchone()
        if document is None or document["issuer_id"] != issuer_id:
            raise ValidationError("Citation document is absent or belongs to another issuer")
        if hashlib.sha256(document["content"]).hexdigest() != document["sha256"]:
            raise ValidationError("Evidence integrity failure")
        return {
            "issuer_id": issuer_id, "document_id": document_id,
            "locator": text(locator, "locator", 1000),
            "quote": text(quote, "quote", 10000),
            "analyst": text(analyst, "analyst", 200),
        }

    def add_claim(
        self, *, issuer_id: str, key: str, value: str, unit: str, kind: str,
        document_id: str, locator: str, quote: str, analyst: str,
        horizon: str = "ALL", period_end: str | None = None,
        supersedes: str | None = None,
    ) -> dict:
        result = self._citation(issuer_id, document_id, locator, quote, analyst)
        result.update(
            id=uuid4().hex, key=metric_key(key), value=text(value, "value"),
            unit=text(unit, "unit", 80), kind=enum_value(ClaimKind, kind),
            horizon=enum_value(Horizon, horizon), recorded_at=iso(utc_now()),
            period_end=None, supersedes=supersedes,
        )
        if period_end is not None:
            period = timestamp(period_end, "period_end")
            if period > timestamp(result["recorded_at"]):
                raise ValidationError("period_end cannot be in the future")
            publication = self.connection.execute(
                "SELECT published_at FROM documents WHERE id=?", (document_id,)
            ).fetchone()["published_at"]
            if result["kind"] == "FACT" and period > timestamp(publication):
                raise ValidationError("A fact's period/observation cannot follow its source publication")
            result["period_end"] = iso(period)
        if supersedes is not None:
            prior = self.connection.execute(
                "SELECT * FROM claims WHERE id=?", (text(supersedes, "supersedes", 32),)
            ).fetchone()
            if prior is None or any(
                prior[key] != result[key] for key in ("issuer_id", "key", "horizon", "kind")
            ):
                raise ValidationError("Correction must supersede the same issuer/key/horizon/kind")
        with self.connection:
            self.connection.execute(
                """INSERT INTO claims VALUES
                (:id,:issuer_id,:key,:value,:unit,:kind,:horizon,:period_end,
                 :document_id,:locator,:quote,:analyst,:recorded_at,:supersedes)""", result,
            )
        return result

    def add_risk(
        self, *, issuer_id: str, severity: str, rationale: str,
        document_id: str, locator: str, quote: str, analyst: str,
        horizon: str = "ALL",
    ) -> dict:
        result = self._citation(issuer_id, document_id, locator, quote, analyst)
        if severity not in {"BLOCK", "HIGH", "MEDIUM", "LOW"}:
            raise ValidationError("Invalid risk severity")
        result.update(
            id=uuid4().hex, severity=severity, rationale=text(rationale, "rationale", 5000),
            horizon=enum_value(Horizon, horizon), recorded_at=iso(utc_now()),
            kind=ClaimKind.ANALYST_OPINION.value,
        )
        with self.connection:
            self.connection.execute(
                """INSERT INTO risks VALUES
                (:id,:issuer_id,:horizon,:severity,:rationale,:document_id,
                 :locator,:quote,:analyst,:kind,:recorded_at)""", result,
            )
        return result

    def verify(self) -> dict:
        quick_check = self.connection.execute("PRAGMA quick_check").fetchone()[0]
        if quick_check != "ok" or self.connection.execute("PRAGMA foreign_key_check").fetchone():
            raise ValidationError("Database integrity failure")
        count = 0
        for row in self.connection.execute("SELECT id, content, sha256 FROM documents"):
            if hashlib.sha256(row["content"]).hexdigest() != row["sha256"]:
                raise ValidationError(f"Evidence integrity failure: {row['id']}")
            count += 1
        return {"status": "OK", "documents_verified": count, "schema_version": SCHEMA_VERSION}

    def snapshot(self, issuer_id: str, as_of: str) -> dict:
        issuer_id = identifier(issuer_id)
        cutoff = timestamp(as_of, "as_of")
        if cutoff > utc_now():
            raise ValidationError("as_of cannot be in the future")
        # One SQLite read transaction: hashes and the selected rows share a snapshot.
        self.connection.execute("BEGIN")
        try:
            self.verify()
            documents = {}
            for row in self.connection.execute(
                "SELECT * FROM documents WHERE issuer_id=?", (issuer_id,)
            ):
                if all(timestamp(row[key]) <= cutoff for key in (
                    "published_at", "captured_at", "recorded_at"
                )):
                    doc = dict(row)
                    del doc["content"]
                    documents[row["id"]] = doc
            records = {}
            for table in ("claims", "risks"):
                rows = self.connection.execute(
                    f"SELECT * FROM {table} WHERE issuer_id=? ORDER BY recorded_at, id",
                    (issuer_id,),
                )
                records[table] = [
                    dict(row) for row in rows
                    if row["document_id"] in documents
                    and timestamp(row["recorded_at"]) <= cutoff
                ]
            superseded = {row["supersedes"] for row in records["claims"] if row["supersedes"]}
            records["claims"] = [
                row for row in records["claims"] if row["id"] not in superseded
            ]
            return {"documents": documents, **records}
        finally:
            self.connection.rollback()
