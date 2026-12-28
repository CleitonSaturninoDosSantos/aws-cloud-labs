#!/usr/bin/env python3
"""Validate local Markdown links, fenced blocks, and obvious committed secrets."""
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
SECRET_PATTERNS = (
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
)

markdown_files = [ROOT / "README.md"]
docs_dir = ROOT / "docs"
if docs_dir.exists():
    markdown_files.extend(sorted(docs_dir.rglob("*.md")))

errors = []
checked_links = 0

if not markdown_files[0].is_file():
    errors.append("README.md is missing")

for path in markdown_files:
    if not path.is_file():
        continue
    content = path.read_text(encoding="utf-8")
    relative = path.relative_to(ROOT)

    fence = None
    for line_number, line in enumerate(content.splitlines(), start=1):
        match = re.match(r"^\s*(`{3,}|~{3,})", line)
        if match:
            token = match.group(1)
            if fence is None:
                fence = (token[0], len(token))
            elif token[0] == fence[0] and len(token) >= fence[1]:
                fence = None
    if fence is not None:
        errors.append(f"{relative}: unclosed fenced code block")

    for pattern in SECRET_PATTERNS:
        if pattern.search(content):
            errors.append(f"{relative}: possible credential or private-key material")

    for match in LINK_RE.finditer(content):
        target = match.group(1).strip().split()[0].strip("<>")
        parsed = urlsplit(target)
        if parsed.scheme or parsed.netloc or not parsed.path:
            continue
        checked_links += 1
        local_path = Path(unquote(parsed.path))
        candidate = (path.parent / local_path).resolve()
        if not candidate.is_relative_to(ROOT):
            errors.append(f"{relative}: link escapes repository: {target}")
        elif not candidate.exists():
            errors.append(f"{relative}: broken local link: {target}")

if errors:
    print("Documentation checks failed:")
    for error in errors:
        print(f"- {error}")
    sys.exit(1)

print(
    f"OK: {len(markdown_files)} Markdown files, {checked_links} local links; "
    "fences balanced and no obvious committed secrets detected."
)
