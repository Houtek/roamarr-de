"""Build patch 0013: comparisons that must survive translation, plus small display fixes.

Run inside src/ with 0001-0012 applied. Every anchor must occur exactly once, or this exits non-zero.

1. The trip page compares display labels that the tables translate, so in the German build the branch
   never fires (found 2026-12-07, verified live on roamarr-test):
   - Notes panel: `row.label === 'Notes'` renders notes as Markdown; the label comes from DETAIL_LABELS in
     lib/segmentDetailsDisplay.ts ("Notizen" in German), so links and formatting showed as raw text.
     Fix: compare against NOTES_ROW_LABEL, exported from the same map, so it follows the translation.
   - Details panel: `row.label === 'Payment card'` shows card benefits; the label is translated in the same
     file ("Zahlungskarte"). Fix: compare the row icon; only the payment-card row uses icon 'card' in
     segmentDetailRows (the other 'card' icon is in a different function, the timeline meta items).
2. lib/segmentDetailsDisplay.ts: detail keys stored by the segment forms but missing from DETAIL_LABELS fell
   back to humanizeDetailKey ("From", "Seat", ...), which no table reaches. Add English labels (the tables
   translate them); hide `place_id`, an internal id.
3. Trip page view switcher: viewModeLabel() capitalised the data key ('timeline' -> 'Timeline'); the keys
   stay (state, icon switch), only the display name is German.
4. Trip page footer `Created … · Updated …`: `<span> · </span>` is trimmed to `<span>·</span>` by the
   Svelte compiler (also in English). Use an expression so the spaces survive.
5. AddSegmentFormShell: the heading lowercased the type label for English ("Add hotel"); German nouns are
   capitalised ("Hotel hinzufügen"). Keep the label as is.
6. Visited places "Clear all" flash: German plural via pl() (see the entry below).
"""
import sys

edits = {
    'lib/segmentDetailsDisplay.ts': [
        ("\tmeetingPoint: 'Meeting point'\n};\n",
         "\tmeetingPoint: 'Meeting point',\n"
         "\tfrom: 'From',\n"
         "\taircraft: 'Aircraft',\n"
         "\tcabin: 'Cabin',\n"
         "\tcategory: 'Category',\n"
         "\tdropoff: 'Drop-off',\n"
         "\tpassengers: 'Passengers',\n"
         "\tseat: 'Seat'\n"
         "};\n\n"
         "/** Label of the free-text notes row; the trip page renders this row as Markdown. Compare against this,\n"
         " * not a literal, so the comparison follows a translated label. */\n"
         "export const NOTES_ROW_LABEL = DETAIL_LABELS.notes;\n"),
        ("if (isEmptyDetailValue(value)) continue;",
         "if (isEmptyDetailValue(value) || key === 'place_id') continue;"),
    ],
    'routes/trips/[id]/+page.svelte': [
        ("import { segmentNotesRows } from '$lib/segmentDetailsDisplay';",
         "import { segmentNotesRows, NOTES_ROW_LABEL } from '$lib/segmentDetailsDisplay';"),
        ("row.label === 'Notes'", "row.label === NOTES_ROW_LABEL"),
        ("row.label === 'Payment card' &&", "row.icon === 'card' &&"),
        ("\tfunction viewModeLabel(mode: ViewMode) {\n\t\treturn mode[0].toUpperCase() + mode.slice(1);\n\t}",
         "\tconst VIEW_MODE_LABELS_DE: Record<ViewMode, string> = { timeline: 'Zeitleiste', list: 'Liste', board: 'Board' };\n"
         "\tfunction viewModeLabel(mode: ViewMode) {\n\t\treturn VIEW_MODE_LABELS_DE[mode];\n\t}"),
        ("<span> · </span>", "<span>{' · '}</span>"),
    ],
    'lib/components/segments/AddSegmentFormShell.svelte': [
        ("m.segment_new_title({ label: label.toLowerCase() })", "m.segment_new_title({ label })"),
    ],
    # 6. Visited countries/states "Clear all" flash builds an English plural from code (0005 covers the
    #    sibling "Marked … from past trips" message); pl() is imported into this file by 0005.
    'routes/profile/visited/shared.server.ts': [
        ("\t\t\tconst label =\n\t\t\t\tkind === 'state' ? (n === 1 ? 'state' : 'states') : n === 1 ? 'country' : 'countries';\n"
         "\t\t\tsetFlash(cookies, `Cleared ${n} ${label}.`);",
         "\t\t\tconst label = kind === 'state' ? pl(n, 'US-Bundesstaat', 'US-Bundesstaaten') : pl(n, 'Land', 'Länder');\n"
         "\t\t\tsetFlash(cookies, `${label} entfernt.`);"),
    ],
}

bad = 0
for path, reps in edits.items():
    t = open(path, encoding='utf-8').read()
    for a, b in reps:
        c = t.count(a)
        if c != 1:
            print(f'{path}: expected 1 match, found {c}: {a[:70]!r}', file=sys.stderr)
            bad += 1
            continue
        t = t.replace(a, b)
    open(path, 'w', encoding='utf-8').write(t)
sys.exit(1 if bad else 0)
