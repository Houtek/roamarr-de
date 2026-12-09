"""Build patch 0022: keep the space before text that opens an {#if} block (2026-12-09).

Run inside src/ with 0001-0021 applied. Every anchor must occur exactly once, or this exits non-zero.

Upstream bug (English too): Svelte 5 trims whitespace at the start of a block's content, so inline
text followed by `{#if x} more` renders without the space. Seen on prod: Admin -> Maps showed
"ready(downloaded 2026-12-09 12:18)" (German: "bereit(heruntergeladen ...)"); the 2FA card has the
same shape ("Enabled since ..." renders as "Enabledsince ..."). Proven with the svelte server
renderer: ` (downloaded` inside the block loses its space, `{' '}(downloaded` keeps it.

Fix: an explicit `{' '}` expression as the block's first node. The following text node keeps its
English key ("(downloaded", "since"), so de.json needs no change.
"""
import sys

EDITS = [
    ('routes/general/+page.svelte',
     'ready{#if m.textureImportedAt} (downloaded ',
     "ready{#if m.textureImportedAt}{' '}(downloaded "),
    ('routes/profile/security/+page.svelte',
     'Enabled{#if tfa.enabledAt} since ',
     "Enabled{#if tfa.enabledAt}{' '}since "),
]
for path, old, new in EDITS:
    t = open(path, encoding='utf-8').read()
    if t.count(old) != 1:
        print(f'{path}: expected 1 anchor {old!r}, found {t.count(old)}', file=sys.stderr)
        sys.exit(1)
    open(path, 'w', encoding='utf-8').write(t.replace(old, new))
