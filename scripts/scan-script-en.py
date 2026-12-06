"""Heuristic scan for English UI sentences left in script code of a patched tree.
Usage: scan_script_en.py <patched-src> [out.json]
Candidates: '...' / "..." / `...` literals in .svelte and non-test .ts under src/ (not lib/server/ logs) that look like
UI prose: start with a capital letter, contain a space, at least 3 words, English stop/UI words, no German letters.
Server-side fail()/error() messages ARE included (they are shown in forms). Prints counts per file + a sample."""
import json, os, re, sys, collections
src = sys.argv[1]
LIT = re.compile(r"""'((?:[^'\\\n]|\\.){12,})'|"((?:[^"\\\n]|\\.){12,})"|`((?:[^`\\]|\\.){12,})`""")
EN = re.compile(r"\b(the|your|you|this|these|that|and|with|from|for|to|of|no|not|is|are|be|could|can|cannot|must|failed|invalid|required|already|delete|remove|save|saved|add|create|created|updated|deleted|select|enter|please|yet)\b", re.I)
SKIP_FILE = re.compile(r"(\.test\.ts|\.spec\.ts|/paraglide/|/messages/|lib/server/db/|migrations?/|seed)")
SKIP_LIT = re.compile(r"(^[a-z_.:/-]+$|https?://|\bSELECT\b|\[data-|^\s*<|=>|console\.|[äöüÄÖÜß])")
hits = collections.defaultdict(list)
for root, _, files in os.walk(src):
    for f in files:
        if not f.endswith(('.svelte', '.ts')):
            continue
        p = os.path.join(root, f); rel = os.path.relpath(p, src)
        if SKIP_FILE.search(rel):
            continue
        t = open(p, encoding='utf-8').read()
        if f.endswith('.svelte'):
            # only <script> blocks; markup text is the tables' job (and is reported by apply.mjs)
            t = '\n'.join(re.findall(r'<script[^>]*>(.*?)</script>', t, re.S))
        for m in LIT.finditer(t):
            s = next(g for g in m.groups() if g is not None)
            if SKIP_LIT.search(s) or not re.match(r'^[A-Z]', s) or s.count(' ') < 2:
                continue
            line = t.rfind('\n', 0, m.start())
            ctx = t[line + 1:m.start()].strip()
            if re.search(r'(logger|log|console)\.\w+\($|throw new Error\($|new Error\($', ctx):
                continue  # logs / internal errors
            if len(EN.findall(s)) >= 1:
                hits[rel].append(s)
tot = sum(len(v) for v in hits.values())
print(f'{tot} candidate literals in {len(hits)} files')
for rel, v in sorted(hits.items(), key=lambda kv: -len(kv[1]))[:40]:
    print(f'{len(v):4} {rel}')
if len(sys.argv) > 2:
    json.dump(hits, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
