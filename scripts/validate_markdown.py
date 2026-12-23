#!/usr/bin/env python3
"""Validate README headings, external URLs, and repository-local links."""

from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
LINK_RE = re.compile(r"!??\[[^\]]*\]\(([^)]+)\)|<((?:\.\.?/|#)[^>]+)>")
HEADING_RE = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$")


def strip_code_blocks(lines):
    """Return lines outside fenced code blocks so examples are not linted."""
    result = []
    fence = None
    for line in lines:
        marker = re.match(r"^\s*(`{3,}|~{3,})", line)
        if marker:
            token = marker.group(1)[0]
            if fence is None:
                fence = token
            elif token == fence:
                fence = None
            result.append("")
        else:
            result.append("" if fence else line)
    return result


def main():
    lines = strip_code_blocks(README.read_text(encoding="utf-8").splitlines())
    errors = []
    headings = {}
    external_urls = {}

    for number, line in enumerate(lines, 1):
        heading_match = HEADING_RE.match(line)
        if heading_match:
            heading = heading_match.group(1).strip().casefold()
            if heading in headings:
                errors.append(
                    f"README.md:{number}: duplicate heading (first on line {headings[heading]}): {heading}"
                )
            else:
                headings[heading] = number

        for match in LINK_RE.finditer(line):
            target = (match.group(1) or match.group(2) or "").strip()
            if not target or target.startswith(("mailto:", "tel:")):
                continue
            parsed = urlsplit(target)
            if parsed.scheme in ("http", "https"):
                if target in external_urls:
                    errors.append(
                        f"README.md:{number}: repeated external URL (first on line {external_urls[target]}): {target}"
                    )
                else:
                    external_urls[target] = number
                continue
            if parsed.scheme or target.startswith("//"):
                continue
            path = unquote(parsed.path)
            if not path:
                continue
            candidate = (ROOT / path).resolve()
            if ROOT.resolve() not in candidate.parents and candidate != ROOT.resolve():
                errors.append(f"README.md:{number}: local link escapes repository: {target}")
            elif not candidate.exists():
                errors.append(f"README.md:{number}: missing local target: {target}")

    if errors:
        print("\n".join(errors))
        print(f"\n{len(errors)} issue(s) found.")
        return 1

    print(
        "README check passed: "
        f"{len(headings)} unique headings, "
        f"{len(external_urls)} unique external URLs, "
        "and all repository-local targets exist."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
