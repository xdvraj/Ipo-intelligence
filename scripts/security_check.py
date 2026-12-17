"""Bounded source security regression check; not a full security/CVE audit."""

import ast
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
BLOCKED_MODULES = {
    "subprocess", "socket", "http", "requests", "httpx", "aiohttp",
    "pickle", "marshal", "ctypes", "ftplib", "telnetlib",
}
BLOCKED_CALLS = {"eval", "exec", "compile", "__import__", "os.system", "os.popen"}
SECRET_PATTERNS = (
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"""(?i)(?:api_key|access_token|password)\s*=\s*["'][A-Za-z0-9_/-]{20,}["']"""),
)


def inspect_source(source: str, label: str) -> list[str]:
    findings = []
    tree = ast.parse(source, filename=label)
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""]
        for name in names:
            if name.split(".")[0] in BLOCKED_MODULES or (
                name == "urllib" or (name.startswith("urllib.") and name != "urllib.parse")
            ):
                findings.append(f"{label}:{node.lineno}: blocked runtime import {name}")
        if isinstance(node, ast.Call):
            function = ast.unparse(node.func)
            if function in BLOCKED_CALLS:
                findings.append(f"{label}:{node.lineno}: blocked execution call {function}")
    return findings


def run(root: Path = ROOT) -> dict:
    findings, source_count, secret_count = [], 0, 0
    for directory in ("ipo_intelligence", "scripts"):
        for path in sorted((root / directory).glob("*.py")):
            source = path.read_text(encoding="utf-8")
            findings.extend(inspect_source(source, str(path.relative_to(root))))
            source_count += 1
    # Explicit project locations only: never scan local private evidence/database data.
    candidates = list(root.glob("*.md")) + list(root.glob("*.toml"))
    for directory in ("ipo_intelligence", "scripts", "tests", "docs", ".opencode", "examples"):
        candidates.extend(
            path for path in (root / directory).rglob("*")
            if path.suffix in {".py", ".md", ".json", ".toml"}
        )
    for path in sorted(set(candidates)):
        source = path.read_text(encoding="utf-8")
        for pattern in SECRET_PATTERNS:
            if pattern.search(source):
                findings.append(f"{path.relative_to(root)}: possible embedded credential/private key")
        secret_count += 1
    return {
        "status": "PASS" if not findings else "FAIL",
        "runtime_sources_checked": source_count,
        "project_text_files_checked": secret_count,
        "findings": findings,
        "scope": "Bounded AST/pattern regression check, not a complete audit or CVE scan",
    }


if __name__ == "__main__":
    import json

    result = run()
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["status"] == "PASS" else 1)
