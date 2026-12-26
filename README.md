# LinkLint

A small, offline command-line tool for finding broken local links in Markdown.
It reports the source file, line, and reason without modifying a file.

## Try it

Requires Python 3.10+; no packages to install.

```sh
python3 linklint.py examples/broken
python3 linklint.py examples/fixed
python3 -m unittest discover -s tests -v
```

The broken example reports a missing file and a stale heading (exit 1).
The fixed example reports no issues (exit 0). Invalid CLI arguments exit 2.

## Scope

Checks relative inline links in UTF-8 `.md` files and fragments pointing to
ATX headings (headings written with `#`). Supports percent-encoded paths,
angle-bracket destinations, and numbered duplicate slugs for plain headings.
Ignores external and root-relative URLs, inline code, fenced code, and HTML
comments. Paths that resolve outside the scan root are reported, not read.
Reference links, images, HTML anchors, Setext headings, destinations with
unescaped parentheses, and exact GitHub slug parity are outside this initial
version. This is a focused checker, not a complete Markdown parser.

All examples are fictional. The checker does not make network requests.
