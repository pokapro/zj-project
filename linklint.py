"""Check local links in a small, documented subset of Markdown."""

import argparse
from dataclasses import dataclass
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit


INLINE = re.compile(r'(?<!!)\[[^\]\n]*\]\(\s*(?:<([^>\n]+)>|([^\s()]*))(?:\s+"[^"]*")?\s*\)')
FENCE = re.compile(r'^ {0,3}(`{3,}|~{3,})(.*)$')
HEADING = re.compile(r'^ {0,3}#{1,6}[ \t]+(.*)$')
HIDDEN = re.compile(r'(`+)[^`\n]+\1|<!--.*?(?:-->|\Z)', re.S)


@dataclass
class Document:
    headings: set[str]
    links: list[tuple[int, str]]


def read_document(path):
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    visible, fence = [], None
    for line in lines:
        mark = FENCE.match(line)
        if fence:
            if mark and mark[1][0] == fence[0] and len(mark[1]) >= len(fence) and not mark[2].strip():
                fence = None
            visible.append("\n")
        elif mark:
            fence = mark[1]
            visible.append("\n")
        else:
            visible.append(line)
    content = "".join(visible)
    uncommented = re.sub(r'<!--.*?(?:-->|\Z)', lambda m: "\n" * m[0].count("\n"), content, flags=re.S)
    headings, links = set(), []
    for number, line in enumerate(uncommented.splitlines(), 1):
        heading = HEADING.match(line)
        if heading:
            title = re.sub(r'\s+#+\s*$', '', heading[1]).strip().lower()
            slug = re.sub(r'[^\w\- ]', '', title).replace(' ', '-')
            candidate, suffix = slug, 1
            while candidate in headings:
                candidate = f"{slug}-{suffix}"
                suffix += 1
            if slug:
                headings.add(candidate)
        for link in INLINE.finditer(HIDDEN.sub('', line)):
            links.append((number, link[1] if link[1] is not None else link[2]))
    return Document(headings, links)


def check(root):
    cache = {}

    def document(path):
        if path not in cache:
            cache[path] = read_document(path)
        return cache[path]

    issues = []
    files = sorted(p for p in root.rglob("*.md")
                   if not p.is_symlink() and not any(part.startswith(".") for part in p.relative_to(root).parts))
    for path in files:
        label = path.relative_to(root)
        try:
            current = document(path)
        except (OSError, UnicodeError):
            issues.append(f"{label}: cannot read Markdown as UTF-8")
            continue
        for line, link in current.links:
            prefix = f"{label}:{line}: "
            if not link or link.startswith(("/", "\\")):
                continue
            try:
                url = urlsplit(link)
                if url.scheme or url.netloc:
                    continue
                target = (path.parent / unquote(url.path)).resolve() if url.path else path
                if not target.is_relative_to(root):
                    issues.append(f"{prefix}target outside scan root: {link}")
                elif not target.exists():
                    issues.append(f"{prefix}missing target: {link}")
                elif (url.fragment and target.is_file() and target.suffix == ".md"
                      and unquote(url.fragment) not in document(target).headings):
                    issues.append(f"{prefix}missing heading: {link}")
            except (OSError, UnicodeError, ValueError, RuntimeError):
                issues.append(f"{prefix}cannot inspect target: {link}")
    return len(files), issues


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=Path("."))
    args = parser.parse_args(argv)
    if not args.directory.is_dir():
        parser.error("directory must exist")
    count, issues = check(args.directory.resolve())
    for issue in issues:
        print(issue, file=sys.stderr)
    print(f"Checked {count} Markdown file(s); {len(issues)} issue(s).")
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
