#!/usr/bin/env python3
"""List template literals in Svelte files whose static text still looks English.

usage: scripts/scan-template-en.py <patched>/src

Run on the PATCHED tree after build-de.sh. Catches short templates such as
`Weather ${n}` or `${n} sessions` that `templates.mjs extract` and
scan-markup-templates.py skip (found 2026-12-17: 36 such templates were still
English in the German build). Heuristic: an English UI word in the static text,
no German word or umlaut. Skipped as noise: URL paths, element ids built from
a prefix (`budget-amount-${x}`), and grid.js "Failed to load …" errors, which
GridTable never shows. Every hit still needs a look at its context before it
goes into de.templates.json.
"""
import pathlib
import re
import sys

EN = re.compile(r"\b(the|and|for|with|of|on|from|to|Delete|Edit|Open|Add|Remove|Show|Hide|Copy|Save|items?|users?|"
                r"days?|hours?|minutes?|nights?|stops?|segments?|trips?|photos?|links?|ago|left|more|less|selected|"
                r"failed|error|Weather|Reminders|Expired|Expiring|requirement|budget|amount|sessions?|imported)\b", re.I)
GER = re.compile(r"[äöüßÄÖÜ„“]|\b(und|der|die|das|für|von|mit|löschen|bearbeiten|öffnen|nicht|wurde|Reise|Tage?n?)\b")
TPL = re.compile(r"`([^`]*\$\{[^`]*)`")
NOISE = re.compile(r"^/|^[\w-]*-\$\{|^\$\{[^}]*\}-[\w-]+$|^Failed to load ")


def main(root: pathlib.Path) -> int:
    hits = 0
    for p in sorted(root.rglob("*.svelte")):
        s = p.read_text(encoding="utf-8")
        for m in TPL.finditer(s):
            lit = m.group(1)
            if len(lit) > 300 or NOISE.search(lit):
                continue
            static = re.sub(r"\$\{[^}]*\}", " ", lit)
            static = re.sub(r"<[^>]*>|[a-z-]+=\"[^\"]*\"|var\(--[^)]*\)", " ", static)
            if EN.search(static) and not GER.search(static) and re.search(r"[A-Za-z]{3,}", static):
                line = s[: m.start()].count("\n") + 1
                print(f"{p.relative_to(root)}:{line} | {lit[:110]!r}")
                hits += 1
    print(f"{hits} English-looking template literal(s)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(pathlib.Path(sys.argv[1])))
