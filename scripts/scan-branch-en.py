#!/usr/bin/env python3
"""List English string literals in Svelte markup expressions ({cond ? 'A' : 'B'}, {x ?? 'C'}).

usage: scripts/scan-branch-en.py <patched>/src

Run on the PATCHED tree after build-de.sh, next to scan-template-en.py. Neither the markup report
nor the script scans see quoted literals inside markup `{…}` expressions; on 2026-12-17 the user
found "e.g. Pack for Tokyo" there and this scan turned up about 40 more (de.expr.json reaches them as
branches and fallbacks). A literal is listed when every word in it is in the English word list
(/usr/share/dict/american-english, Debian/Ubuntu package `wamerican`), so German text drops out
without a German word list. Skipped: lowercase single tokens (identifiers, icon names), class lists,
format strings, and the names in KEEP. Every hit needs a look at its context before it goes into a
table. Known, deliberate leftovers: the about page's 'unknown' version chip, the admin
database-maintenance sentences (need a patch), the nav label 'Plan' (compared as identity).
"""
import pathlib
import re
import sys

DICT = pathlib.Path("/usr/share/dict/american-english")
KEEP = {"Roamarr", "UTC", "USD", "INBOX", "OK", "Navigation", "Start", "Plan", "Google Places", "OpenStreetMap",
        "Tag", "Land", "AN", "Backup-Code", "Backup-Codes"}  # German usage too, or names
LIT = re.compile(r"'([^'\n]{2,})'|\"([^\"\n]{2,})\"")
WORD = re.compile(r"[A-Za-z]{2,}")


def english_words() -> set[str]:
    if not DICT.exists():
        sys.exit(f"needs {DICT} (apt install wamerican)")
    return {w.strip().lower() for w in DICT.read_text(encoding="utf-8", errors="ignore").splitlines() if w.strip()}


def candidates(root: pathlib.Path, en: set[str]):
    for p in sorted(root.rglob("*.svelte")):
        s = p.read_text(encoding="utf-8")
        markup = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", lambda m: "\n" * m.group(0).count("\n"), s)
        for m in re.finditer(r"\{([^{}]*)\}", markup):
            for a, b in LIT.findall(m.group(1)):
                val = (a or b).strip()
                words = WORD.findall(val)
                if not words or val in KEEP:
                    continue
                if re.search(r"[äöüßÄÖÜ„“\[\]=$]|var\(--", val):
                    continue  # German text, CSS values, code
                if re.fullmatch(r"[a-z0-9_.:/#-]+|[a-z]+[A-Z0-9]\w*", val) or val.startswith(("?/", "+")):
                    continue  # identifiers (also camelCase), icon names, ids, paths, form actions, code fragments
                if re.fullmatch(r"[a-z0-9-]+( [a-z0-9:./-]+)+", val) and "-" in val:
                    continue  # class lists
                if re.search(r"\b(yyyy|MM|dd|HH|mm)\b", val):
                    continue  # date format strings
                if all(w.lower() in en for w in words):
                    yield p.relative_to(root), markup[: m.start()].count("\n") + 1, val


def main(root: pathlib.Path) -> int:
    hits = list(candidates(root, english_words()))
    for path, line, val in hits:
        print(f"{path}:{line} | {val!r}")
    print(f"{len(hits)} English-looking markup literal(s)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(pathlib.Path(sys.argv[1])))
