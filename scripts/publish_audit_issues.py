#!/usr/bin/env python3
"""File deduplicated GitHub issues from security/QA audit JSON reports.

Inspired by MausBot's overnight QA issue publisher:
- Each finding carries a stable `<!-- visualcast-finding: <fingerprint> -->` marker.
- If an open issue with the same marker already exists, it appends a fresh status note
  instead of creating duplicate issues.
- If a previously auto-filed `qa-auto` issue's fingerprint is no longer present in a
  passing run on `main`, it automatically closes the resolved issue with a verification note.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any


MARKER_PREFIX = "<!-- visualcast-finding: "
MARKER_SUFFIX = " -->"


def _gh_json(args: list[str], env: dict[str, str]) -> Any:
    proc = subprocess.run(["gh", *args], env=env, capture_output=True, text=True, check=True)
    return json.loads(proc.stdout) if proc.stdout.strip() else None


def _extract_marker(body: str) -> str | None:
    start = body.find(MARKER_PREFIX)
    if start < 0:
        return None
    end = body.find(MARKER_SUFFIX, start + len(MARKER_PREFIX))
    if end < 0:
        return None
    return body[start + len(MARKER_PREFIX) : end].strip()


def publish_findings(report_path: Path, repo: str, run_url: str = "", dry_run: bool = False) -> dict[str, Any]:
    report = json.loads(report_path.read_text(encoding="utf-8"))
    findings: list[dict[str, Any]] = report.get("findings", [])

    env = os.environ.copy()
    existing_issues: list[dict[str, Any]] = _gh_json(
        [
            "issue",
            "list",
            "--repo",
            repo,
            "--label",
            "qa-auto",
            "--state",
            "open",
            "--limit",
            "100",
            "--json",
            "number,title,body,labels",
        ],
        env,
    ) or []

    open_by_fp: dict[str, dict[str, Any]] = {}
    for issue in existing_issues:
        fp = _extract_marker(issue.get("body") or "")
        if fp:
            open_by_fp[fp] = issue

    active_fps = {f["fingerprint"] for f in findings}
    created: list[str] = []
    updated: list[int] = []
    closed: list[int] = []

    for finding in findings:
        fp = finding["fingerprint"]
        severity = str(finding.get("severity", "medium")).upper()
        title = f"[{severity}] {finding['title']}"
        body = (
            f"{MARKER_PREFIX}{fp}{MARKER_SUFFIX}\n\n"
            f"### Automated Security / QA Finding\n\n"
            f"- **Severity**: `{severity}`\n"
            f"- **Rule**: `{finding.get('rule_id', '')}`\n"
            f"- **Location**: `{finding.get('path', '')}:{finding.get('line', 1)}`\n"
            f"- **Fingerprint**: `{fp}`\n"
            + (f"- **Workflow Run**: {run_url}\n" if run_url else "")
            + f"\n### Details\n{finding.get('detail', '')}\n\n"
            f"### Next Action\n"
            f"Labeled `auto-fix` for automated remediation via a single-responsibility PR.\n"
        )

        if fp in open_by_fp:
            num = int(open_by_fp[fp]["number"])
            if not dry_run:
                note = f"Still reproducible in latest audit run{f' ({run_url})' if run_url else ''}."
                subprocess.run(
                    ["gh", "issue", "comment", str(num), "--repo", repo, "--body", note],
                    env=env,
                    check=True,
                )
            updated.append(num)
            continue

        if dry_run:
            created.append(title)
            continue

        proc = subprocess.run(
            [
                "gh",
                "issue",
                "create",
                "--repo",
                repo,
                "--title",
                title,
                "--label",
                "security,qa-auto,auto-fix",
                "--body",
                body,
            ],
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        created.append(proc.stdout.strip())

    for fp, issue in open_by_fp.items():
        if fp not in active_fps:
            num = int(issue["number"])
            if not dry_run:
                msg = f"Automatically verified resolved in latest `main` audit run{f' ({run_url})' if run_url else ''}. Closing issue."
                subprocess.run(
                    ["gh", "issue", "close", str(num), "--repo", repo, "--comment", msg],
                    env=env,
                    check=True,
                )
            closed.append(num)

    summary = {"created": created, "updated": updated, "closed": closed, "activeFindings": len(findings)}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish deduplicated GitHub issues from VisualCast audit report")
    parser.add_argument("--report", type=Path, required=True, help="Path to security_audit.py JSON report")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "MashellHan/visualcast"))
    parser.add_argument("--run-url", default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    publish_findings(args.report, args.repo, args.run_url, args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
