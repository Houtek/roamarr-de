"""Build patch 0020: readable "Aktionen" button over the trip map header (release 2, 2026-12-07).

Run inside src/ with 0001-0019 applied. Every anchor must occur exactly once, or this exits non-zero.

Upstream bug (light theme and most others): the trip actions button is a `.btn-primary`, whose background in
those themes is `--theme-active` = brand at 18% over TRANSPARENT (hover: `--theme-active-strong`, 28%), with
`--theme-strong` (dark) text. On the plain page that reads as a pale blue button. In the map hero
(`.trip-hero--map`) it sits on the map under a dark scrim, so the "pale blue" becomes dark text on near-black,
and the hover change is invisible too (user report on roamarr-test 2026-12-07: barely visible, no hover).

Fix: inside the map hero only, mix the same brand percentages into the opaque `--theme-panel` instead of
transparent, so the button looks exactly as on the plain page; drop the hero's white text shadow on it.

Not fixed here (recorded in the gap list): the "Globusansicht" chip inside the map layer is painted under
`.trip-hero-map-scrim` (later sibling, up to 92% black at the bottom), so it is dimmed too; fixing the
stacking order needs a browser check of MapLibre's own control z-indexes.
"""
import sys

path = 'app.css'
anchor = ("\t.trip-hero--map .app-user-menu-panel {\n"
          "\t\t--trip-readable: var(--theme-readable-muted, #ffffff);\n"
          "\t\t--trip-readable-strong: var(--theme-strong, #ffffff);\n"
          "\t\ttext-shadow: none;\n"
          "\t}\n")
add = ("\t/* Kit (roamarr-de): the actions button's theme background is a transparent brand tint, which turns into\n"
       "\t   dark-on-near-black over the map. Same tint on the opaque panel colour, as on the plain page. */\n"
       "\t.trip-hero--map .app-user-summary.btn-primary {\n"
       "\t\tbackground: color-mix(in oklab, var(--theme-brand) 18%, var(--theme-panel));\n"
       "\t\tcolor: var(--theme-strong);\n"
       "\t\ttext-shadow: none;\n"
       "\t}\n"
       "\t.trip-hero--map .app-user-summary.btn-primary:hover {\n"
       "\t\tbackground: color-mix(in oklab, var(--theme-brand) 28%, var(--theme-panel));\n"
       "\t}\n")
t = open(path, encoding='utf-8').read()
c = t.count(anchor)
if c != 1:
    print(f'{path}: expected 1 match, found {c}', file=sys.stderr)
    sys.exit(1)
t = t.replace(anchor, anchor + add)
open(path, 'w', encoding='utf-8').write(t)
