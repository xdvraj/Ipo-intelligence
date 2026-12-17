"""Offline JSON CLI. Never imports network clients or broker adapters."""

import argparse
import json
from pathlib import Path
import sqlite3
import sys

from .assessment import assess
from .calculations import compare_exits, size_position
from .domain import ValidationError
from .store import Store


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValidationError("Duplicate JSON key")
        result[key] = value
    return result


def _reject_constant(_):
    raise ValidationError("Non-finite JSON numbers are not permitted")


def load_object(path):
    with Path(path).open("r", encoding="utf-8") as stream:
        content = stream.read(10 * 1024 * 1024 + 1)
    if len(content) > 10 * 1024 * 1024:
        raise ValidationError("JSON input exceeds 10 MiB characters")
    result = json.loads(
        content, object_pairs_hook=_unique_object, parse_constant=_reject_constant
    )
    if not isinstance(result, dict):
        raise ValidationError("JSON input must be an object")
    return result


def parser():
    root = argparse.ArgumentParser(description="Offline IPO evidence and scenario research")
    root.add_argument("--db", default="data/research.sqlite3", help="Local SQLite ledger")
    commands = root.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="Initialize or validate schema; never reset a ledger")
    commands.add_parser("verify", help="Verify database and evidence byte integrity")
    importer = commands.add_parser("import-evidence", help="Import a manually obtained official file")
    importer.add_argument("--file", required=True)
    importer.add_argument("--metadata", required=True, help="Metadata JSON file")
    for command in ("add-claim", "add-risk", "size", "compare-exits"):
        sub = commands.add_parser(command)
        sub.add_argument("--input", required=True, help="Strict JSON object file")
    assessment = commands.add_parser("assess", help="Evidence/risk triage, not a buy recommendation")
    assessment.add_argument("--issuer", required=True)
    assessment.add_argument("--as-of", help="Aware ISO-8601 cutoff; default current UTC")
    return root


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command in ("size", "compare-exits"):
            function = size_position if args.command == "size" else compare_exits
            result = function(**load_object(args.input))
        else:
            with Store(args.db, create=args.command == "init") as store:
                if args.command == "init":
                    result = {**store.verify(), "status": "INITIALIZED"}
                elif args.command == "verify":
                    result = store.verify()
                elif args.command == "import-evidence":
                    metadata = load_object(args.metadata)
                    if "file" in metadata:
                        raise ValidationError("file belongs in --file, not metadata")
                    result = store.import_document(args.file, **metadata)
                elif args.command in ("add-claim", "add-risk"):
                    method = store.add_claim if args.command == "add-claim" else store.add_risk
                    result = method(**load_object(args.input))
                else:
                    result = assess(store, args.issuer, args.as_of)
        print(json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False))
        return 0
    except (ValidationError, OSError, sqlite3.Error, ValueError, TypeError, RecursionError) as exc:
        # Do not print input contents, source quotes, tracebacks or SQL parameters.
        if isinstance(exc, ValidationError):
            message = str(exc)
        elif isinstance(exc, TypeError):
            message = "Invalid input fields or types; see docs/USAGE.md"
        elif isinstance(exc, (ValueError, RecursionError)):
            message = "Invalid input encoding or JSON"
        else:
            message = "Local file/database operation failed; check paths, access and schema"
        print(json.dumps({"status": "ERROR", "error": message}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
