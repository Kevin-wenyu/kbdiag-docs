#!/usr/bin/env python3
"""PR task-card, conventional title, and granularity gate for kbdiag-docs."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

REQUIRED_SECTIONS = [
    "验收标准",
    "用户批准",
    "影响清单",
    "验证证据",
    "NOT RUN 项",
    "风险与回滚",
]

PLACEHOLDER_ONLY_RE = re.compile(r"^(?:todo|tbd|待补充|待填写|\.\.\.|-|\*)+$", re.IGNORECASE)
CONVENTIONAL_TITLE_RE = re.compile(
    r"^(?:feat|fix|security|docs|test|refactor|chore|ci)(?:\([a-zA-Z0-9._/-]+\))?(?:!)?:\s+\S+"
)
MERGE_TITLE_RE = re.compile(r"^Merge (?:branch|pull request)\b")
GRANULARITY_EXCLUDE = ("cli-manifest.json", "content/docs/cli-reference.md", "content/docs/cli-reference.zh.md", "content/docs/command-matrix.md", "content/docs/command-matrix.zh.md")
MAX_FILES_WARN = 20
MAX_LINES_WARN = 800


def strip_html_comments(text: str) -> str:
    return re.sub(r"<!--[\s\S]*?-->", "", text)


def parse_sections(body: str) -> dict[str, str]:
    cleaned = strip_html_comments(body or "")
    matches = list(re.finditer(r"(?m)^#{2,3}\s+(.+?)\s*$", cleaned))
    sections: dict[str, str] = {}
    for i, m in enumerate(matches):
        heading = m.group(1).strip()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(cleaned)
        sections[heading] = cleaned[start:end].strip()
    return sections


def is_meaningful_content(content: str) -> bool:
    lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
    if not lines:
        return False
    return any(not PLACEHOLDER_ONLY_RE.match(ln) for ln in lines)


def evaluate_pr(title: str, body: str, files: list[dict]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    sections = parse_sections(body)
    for req in REQUIRED_SECTIONS:
        val = sections.get(req, "")
        if req not in sections:
            errors.append(f"PR body missing mandatory section '## {req}'")
        elif not is_meaningful_content(val):
            errors.append(f"PR body section '## {req}' is empty or placeholder-only")

    impact = sections.get("影响清单", "")
    if impact and not re.search(r"\[[xX]\]", impact):
        errors.append("PR section '## 影响清单' must check at least one [x] item")

    if re.search(r"(?im)^-\s*\[[xX]\]\s*双仓", impact):
        if "kbdiag" not in (body or "") or not re.search(
            r"(?:kbdiag(?:/pull/|/commit/|#|\s+[0-9a-f]{7,40})|https://github\.com/[^/\s]+/kbdiag/)",
            body or "",
        ):
            errors.append(
                "Dual-repo ('双仓') is checked in '## 影响清单', but no kbdiag main-repo PR/commit reference was found"
            )

    if not MERGE_TITLE_RE.match(title or "") and not CONVENTIONAL_TITLE_RE.match(title or ""):
        errors.append(
            f"PR title {title!r} must follow Conventional Commits: feat|fix|security|docs|test|refactor|chore|ci[(scope)]: summary"
        )

    substantive = [f for f in files if f.get("filename", "") not in GRANULARITY_EXCLUDE]
    sub_count = len(substantive)
    sub_lines = sum(int(f.get("additions", 0)) + int(f.get("deletions", 0)) for f in substantive)
    if sub_count > MAX_FILES_WARN or sub_lines > MAX_LINES_WARN:
        warnings.append(
            f"Large PR granularity warning: {sub_count} substantive files (limit {MAX_FILES_WARN}), {sub_lines} changed lines (limit {MAX_LINES_WARN})."
        )

    return errors, warnings


def github_get_paginated(url: str, token: str) -> list[dict]:
    items: list[dict] = []
    next_url: str | None = url
    while next_url:
        req = urllib.request.Request(
            next_url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "kbdiag-docs-pr-gate",
            },
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            page = json.loads(resp.read().decode("utf-8"))
            if isinstance(page, list):
                items.extend(page)
            link = resp.headers.get("Link", "")
            m = re.search(r'<([^>]+)>;\s*rel="next"', link)
            next_url = m.group(1) if m else None
    return items


def main() -> int:
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    if not event_path or not Path(event_path).is_file():
        print("GITHUB_EVENT_PATH missing; cannot inspect PR", file=sys.stderr)
        return 1
    event = json.loads(Path(event_path).read_text(encoding="utf-8"))
    pr = event.get("pull_request")
    if not pr:
        print("No pull_request payload found; skipping.")
        return 0

    title = pr.get("title") or ""
    body = pr.get("body") or ""
    pr_num = pr.get("number")
    repo = os.environ.get("GITHUB_REPOSITORY")
    token = os.environ.get("GITHUB_TOKEN", "")
    files: list[dict] = []
    if repo and pr_num and token:
        files = github_get_paginated(
            f"https://api.github.com/repos/{repo}/pulls/{pr_num}/files?per_page=100",
            token,
        )

    errors, warnings = evaluate_pr(title, body, files)
    summary = ["### PR Task Card & Hygiene Report", ""]
    for w in warnings:
        summary.append(f"- **Warning**: {w}")
        print(f"::warning::{w}")
    for e in errors:
        summary.append(f"- **FAIL**: {e}")
        print(f"::error::{e}", file=sys.stderr)
    if not errors and not warnings:
        summary.append("- **PASS**: All task card and hygiene checks passed.")

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as sf:
            sf.write("\n".join(summary) + "\n")

    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
