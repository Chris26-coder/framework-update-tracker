"""
Markdown framework parser for GitHub-hosted security standards.

Extracts structured headings / list items (e.g., API1:2023, A01:2021,
CICD-SEC-01, K01, MASVS-AUTH-1) from Markdown documentation into controls.
"""

from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# Matches common security control IDs in Markdown headings or bullets:
# e.g. "API1:2023 Broken Object Level Authorization", "A01:2021 - Broken Access Control",
#      "CICD-SEC-1:", "K01:", "MASVS-AUTH-1", "1.1 Title"
CONTROL_HEADING_RE = re.compile(
    r"^(?:#{1,4}\s+|[-*]\s+\[?)"
    r"([A-Z]{1,10}(?:[-_][A-Z0-9]+)*\d*(?::\d{4})?)"
    r"\]?(?:\([^)]+\))?\s*[:\-–—]?\s*(.+?)\s*$"
)


def parse_markdown(raw_content: bytes | str) -> list[dict[str, Any]]:
    """Parse a Markdown document into normalized control dicts."""
    text = raw_content.decode("utf-8", errors="replace") if isinstance(raw_content, bytes) else raw_content
    lines = text.splitlines()

    controls: dict[str, dict[str, Any]] = {}
    current_id: str | None = None
    body_lines: list[str] = []

    def _flush() -> None:
        if current_id and current_id in controls:
            body = " ".join(line.strip() for line in body_lines if line.strip())
            controls[current_id]["body"] = body[:4000]

    for line in lines:
        stripped = line.strip()
        m = CONTROL_HEADING_RE.match(stripped)
        if m:
            cid = m.group(1).strip().upper()
            title = re.sub(r"[\*_`]+", "", m.group(2)).strip()
            # Filter out generic markdown words like HTTP, JSON, YAML, NOTE, TODO
            if len(cid) >= 2 and any(ch.isdigit() for ch in cid) and title:
                _flush()
                body_lines = []
                current_id = cid
                if cid not in controls:
                    controls[cid] = {
                        "control_id": cid,
                        "title": title[:300],
                        "body": "",
                        "metadata": {"source_format": "markdown"},
                    }
                continue

        if current_id and stripped and not stripped.startswith("```"):
            body_lines.append(stripped)

    _flush()

    # Fallback: if no numbered control IDs matched, extract top-level headings
    if not controls:
        idx = 1
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("## ") or stripped.startswith("### "):
                title = re.sub(r"^#{2,3}\s+", "", stripped)
                title = re.sub(r"[\[\]\*_`]+", "", title).strip()
                if title and len(title) > 3:
                    cid = f"SEC-{idx:02d}"
                    controls[cid] = {
                        "control_id": cid,
                        "title": title[:300],
                        "body": title,
                        "metadata": {"source_format": "markdown_heading"},
                    }
                    idx += 1

    # Final fallback: whole document hashable entry
    if not controls:
        controls["DOC-MAIN"] = {
            "control_id": "DOC-MAIN",
            "title": "Framework Specification",
            "body": text[:5000].strip(),
            "metadata": {"source_format": "markdown_raw"},
        }

    result = list(controls.values())
    logger.info("Parsed %d controls from Markdown document", len(result))
    return result
