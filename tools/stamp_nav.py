"""Stamp the shared top navigation into every static page under website/.

The navigation is defined once, in tools/site-nav.html. This script copies it into each
page listed in PAGES, between two marker comments. On a page that has no markers yet, it
replaces the page's old <nav>...</nav> block inside <header class="nav">.

    python tools/stamp_nav.py           # rewrite the pages
    python tools/stamp_nav.py --check   # exit 1 if any page differs from tools/site-nav.html

Edit tools/site-nav.html, run the script, commit both. CI runs --check.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "tools" / "site-nav.html"
PAGES = [
    "website/index.html",
    "website/dashboard.html",
    "website/people.html",
    "website/funding.html",
    "website/presentations.html",
    "website/publications.html",
    "website/gaia-events/index.html",
]
START = "<!-- site-nav:start · generated from tools/site-nav.html by tools/stamp_nav.py; edit that file, not this block -->"
END = "<!-- site-nav:end -->"

MARKED = re.compile(r"<!-- site-nav:start.*?-->.*?<!-- site-nav:end -->", re.S)
# First <nav>...</nav> inside <header class="nav">: the hand-copied nav this script replaces once.
LEGACY = re.compile(r'(<header class="nav"[^>]*>.*?)(<nav\b[^>]*>.*?</nav>)', re.S)


def block(indent: str) -> str:
    body = SOURCE.read_text(encoding="utf-8").strip("\n").splitlines()
    lines = [START] + body + [END]
    return "\n".join((indent + line) if line else line for line in lines).lstrip()


def stamp(text: str, path: str) -> str:
    if MARKED.search(text):
        indent = re.search(r"^([ \t]*)<!-- site-nav:start", text, re.M).group(1)
        return MARKED.sub(lambda m: block(indent), text, count=1)
    m = LEGACY.search(text)
    if not m:
        raise SystemExit(f"{path}: no site-nav markers and no <nav> inside <header class=\"nav\">")
    nav_start = m.start(2)
    indent = text[text.rfind("\n", 0, nav_start) + 1 : nav_start]
    return text[:nav_start] + block(indent) + text[m.end(2):]


def main() -> int:
    check = "--check" in sys.argv[1:]
    stale = []
    for rel in PAGES:
        path = ROOT / rel
        old = path.read_text(encoding="utf-8")
        new = stamp(old, rel)
        if new != old:
            stale.append(rel)
            if not check:
                path.write_text(new, encoding="utf-8")
    if check:
        if stale:
            print("Navigation out of date in:", *stale, sep="\n  ")
            print("Run: python tools/stamp_nav.py")
            return 1
        print(f"Navigation up to date in {len(PAGES)} pages.")
        return 0
    print(f"Stamped navigation into {len(stale)} of {len(PAGES)} pages.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
