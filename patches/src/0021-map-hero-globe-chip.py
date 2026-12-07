"""Build patch 0021: undimmed "Globusansicht" chip over the trip map header (release 3, 2026-12-07).

Run inside src/ with 0001-0020 applied. Every anchor must occur exactly once, or this exits non-zero.

Upstream bug (all themes): on a trip with a map header, TripMap's "Globe view" chip sits bottom-left
(`.globe-open--fill`) inside `.trip-hero-map-layer`, which is `isolate` (its own stacking context).
`.trip-hero-map-scrim` is a later SIBLING of that layer and paints over all of it, so the chip's
`z-index: 1` cannot lift it out: it ends up under the scrim's darkest band (82-92% near-black at the
bottom). The GPX-tracks toggle and MapLibre's own controls (both `z-index: 2`) are dimmed the same way.

Fix: move the scrim INTO the map layer, after the map. Inside the one stacking context the scrim is a
positioned `z-index: auto` element, so it still darkens the map canvas (no z-index) exactly as before,
while the chip (1), the GPX toggle (2) and the MapLibre controls (2) now paint above it. Same box: the
scrim is `absolute inset-0` in the layer, which is itself `absolute inset-0` in the hero.
"""
import sys

path = 'routes/trips/[id]/+page.svelte'
old = ("\t\t\t<div class=\"trip-hero-map-layer\">\n"
       "\t\t\t\t<TripMap fill ")
t = open(path, encoding='utf-8').read()
if t.count(old) != 1:
    print(f'{path}: expected 1 map-layer opening, found {t.count(old)}', file=sys.stderr)
    sys.exit(1)

start = t.index(old)
close = "\t\t\t</div>\n\t\t\t<div class=\"trip-hero-map-scrim\"></div>\n"
end = t.find(close, start)
if end < 0 or t.count(close) != 1:
    print(f'{path}: expected 1 layer-close + scrim, found {t.count(close)}', file=sys.stderr)
    sys.exit(1)

new_close = ("\t\t\t\t<!-- Kit (roamarr-de): scrim inside the map layer, so the map controls stack above it -->\n"
             "\t\t\t\t<div class=\"trip-hero-map-scrim\"></div>\n"
             "\t\t\t</div>\n")
t = t[:end] + new_close + t[end + len(close):]
open(path, 'w', encoding='utf-8').write(t)
