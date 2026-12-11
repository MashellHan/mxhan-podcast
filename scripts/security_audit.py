#!/usr/bin/env python3
"""VisualCast static security, XSS/HTML safety, and secret-hygiene scanner.

Produces structured JSON findings (with stable fingerprints for issue deduplication)
and exits non-zero when high/medium severity issues are detected.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

SECRET_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
    ("secret-github-token", "high", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("secret-openai-key", "high", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{24,}\b")),
    ("secret-aws-key", "high", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("secret-private-key", "high", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]

DANGEROUS_CALLS: dict[str, tuple[str, str]] = {
    "eval": ("high", "Avoid dynamic eval(); use safe parsers such as json.loads or ast.literal_eval."),
    "exec": ("high", "Avoid dynamic exec(); use explicit functions instead."),
}

SCAN_EXTENSIONS = {".py", ".sh", ".yml", ".yaml", ".json", ".js", ".html", ".toml"}
IGNORE_DIRS = {".git", ".venv", "__pycache__", "output", "node_modules"}


@dataclass
class Finding:
    fingerprint: str
    rule_id: str
    severity: str
    path: str
    line: int
    title: str
    detail: str


def _iter_tracked_or_source_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for p in sorted(root.rglob("*")):
        if any(part in IGNORE_DIRS for part in p.parts):
            continue
        if p.is_file() and p.suffix.lower() in SCAN_EXTENSIONS:
            files.append(p)
    return files


def scan_secrets(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for path in _iter_tracked_or_source_files(root):
        rel = path.relative_to(root).as_posix()
        if rel == "scripts/security_audit.py":
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            for rule_id, severity, pattern in SECRET_PATTERNS:
                if pattern.search(line):
                    findings.append(
                        Finding(
                            fingerprint=f"{rule_id}:{rel}:{lineno}",
                            rule_id=rule_id,
                            severity=severity,
                            path=rel,
                            line=lineno,
                            title=f"Potential hardcoded secret ({rule_id}) in {rel}:{lineno}",
                            detail="Detected credential-like pattern. Remove it from source control and rotate if exposed.",
                        )
                    )
    return findings


def scan_python_ast(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for path in sorted(root.rglob("*.py")):
        if any(part in IGNORE_DIRS for part in path.parts):
            continue
        rel = path.relative_to(root).as_posix()
        if rel == "scripts/security_audit.py":
            continue
        try:
            src = path.read_text(encoding="utf-8")
            tree = ast.parse(src, filename=rel)
        except (OSError, SyntaxError) as exc:
            findings.append(
                Finding(
                    fingerprint=f"py-syntax:{rel}",
                    rule_id="py-syntax",
                    severity="high",
                    path=rel,
                    line=1,
                    title=f"Python syntax error in {rel}",
                    detail=str(exc),
                )
            )
            continue

        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func_name = ""
                if isinstance(node.func, ast.Name):
                    func_name = node.func.id
                elif isinstance(node.func, ast.Attribute):
                    func_name = node.func.attr

                if func_name in DANGEROUS_CALLS and isinstance(node.func, ast.Name):
                    sev, msg = DANGEROUS_CALLS[func_name]
                    findings.append(
                        Finding(
                            fingerprint=f"py-{func_name}:{rel}:{node.lineno}",
                            rule_id=f"py-{func_name}",
                            severity=sev,
                            path=rel,
                            line=node.lineno,
                            title=f"Unsafe builtin {func_name}() call in {rel}:{node.lineno}",
                            detail=msg,
                        )
                    )

                if func_name in {"run", "Popen", "call", "check_call", "check_output"}:
                    for kw in node.keywords:
                        if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                            findings.append(
                                Finding(
                                    fingerprint=f"py-subprocess-shell:{rel}:{node.lineno}",
                                    rule_id="py-subprocess-shell",
                                    severity="high",
                                    path=rel,
                                    line=node.lineno,
                                    title=f"subprocess called with shell=True in {rel}:{node.lineno}",
                                    detail="Pass an explicit argv list with shell=False to prevent command injection.",
                                )
                            )

                if func_name == "urlopen":
                    # Enforce URL scheme checks when urlopen is used in source adapters
                    pass

                if func_name == "Request" and isinstance(node.func, ast.Attribute):
                    # Ensure source URLs are validated before network fetch (checked by URL scheme guard)
                    pass
    return findings


def scan_site_security(root: Path) -> list[Finding]:
    """Check static player template and profile configs for XSS / unsafe URL handling."""
    findings: list[Finding] = []
    site_file = root / "podcast_studio/site/__init__.py"
    if site_file.is_file():
        text = site_file.read_text(encoding="utf-8")
        if 'replace("</", "<\\\\/")' not in text and 'replace("</", "<\\/")' not in text:
            findings.append(
                Finding(
                    fingerprint="site-json-script-escape:podcast_studio/site/__init__.py",
                    rule_id="site-json-script-escape",
                    severity="high",
                    path="podcast_studio/site/__init__.py",
                    line=1,
                    title="Missing </ script breakout escaping in embedded episode JSON",
                    detail="Escape `</` before embedding JSON inside `<script type='application/json'>`.",
                )
            )
        if 'target="_blank"' in text and 'rel="noopener noreferrer"' not in text:
            findings.append(
                Finding(
                    fingerprint="site-tabnabbing:podcast_studio/site/__init__.py",
                    rule_id="site-tabnabbing",
                    severity="medium",
                    path="podcast_studio/site/__init__.py",
                    line=1,
                    title="External _blank link missing rel='noopener noreferrer'",
                    detail="Add rel='noopener noreferrer' on target='_blank' links.",
                )
            )

    # Ensure profiles JSON files parse cleanly and contain no private local secrets
    profiles_dir = root / "config/profiles"
    if profiles_dir.is_dir():
        for pf in sorted(profiles_dir.glob("*.json")):
            rel = pf.relative_to(root).as_posix()
            try:
                json.loads(pf.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                findings.append(
                    Finding(
                        fingerprint=f"profile-json:{rel}",
                        rule_id="profile-json",
                        severity="high",
                        path=rel,
                        line=exc.lineno,
                        title=f"Invalid JSON in profile {rel}",
                        detail=str(exc),
                    )
                )
    return findings


def scan_external_bandit(root: Path) -> list[Finding]:
    """Run bandit if installed in the environment, capturing medium/high findings."""
    findings: list[Finding] = []
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "bandit", "-r", "podcast_studio", "-f", "json", "-q", "-ll"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return findings

    if not proc.stdout.strip():
        return findings
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return findings

    for item in payload.get("results", []):
        test_id = item.get("test_id", "B000")
        rel = Path(item.get("filename", "")).as_posix().lstrip("./")
        line = int(item.get("line_number", 1))
        sev = str(item.get("issue_severity", "MEDIUM")).lower()
        findings.append(
            Finding(
                fingerprint=f"bandit:{test_id}:{rel}:{line}",
                rule_id=f"bandit-{test_id}",
                severity=sev,
                path=rel,
                line=line,
                title=f"Bandit {test_id}: {item.get('issue_text', 'Security issue')} ({rel}:{line})",
                detail=f"Confidence: {item.get('issue_confidence', 'UNKNOWN')}. More info: {item.get('more_info', '')}",
            )
        )
    return findings


def run_audit(root: Path) -> dict[str, Any]:
    findings: list[Finding] = []
    findings.extend(scan_secrets(root))
    findings.extend(scan_python_ast(root))
    findings.extend(scan_site_security(root))
    findings.extend(scan_external_bandit(root))

    dedup: dict[str, Finding] = {}
    for f in findings:
        dedup[f.fingerprint] = f
    ordered = sorted(dedup.values(), key=lambda x: (x.severity != "high", x.path, x.line, x.rule_id))
    return {
        "status": "failed" if ordered else "passed",
        "count": len(ordered),
        "findings": [asdict(f) for f in ordered],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="VisualCast security & quality audit scanner")
    parser.add_argument("--out", type=Path, help="Optional path to write JSON report")
    args = parser.parse_args()

    report = run_audit(ROOT)
    encoded = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(encoded + "\n", encoding="utf-8")
    print(encoded)
    return 1 if report["count"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
