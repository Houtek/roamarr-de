"""Build patch 0003: German names for derived labels (expense categories, payment statuses).

Run inside src/ with 0001-0002 applied. Every anchor must occur exactly once, or this exits non-zero.

Upstream computes these labels by capitalizing the stored key (`lodging` -> "Lodging", `deposit_paid` ->
"Deposit Paid"). The keys stay the stored values; a German map is consulted first, the upstream
capitalization stays as the fallback for a key the map does not know.

- Expense categories: routes/trips/[id]/+page.svelte (`categorySpending`).
- Payment statuses: lib/segmentPayment.ts `paymentStatusLabel` (moved there from the trip page in v0.61.0;
  used by the trip page's detail rows and by `segmentSideLabel`, the timeline badge). The label is display
  only: `segmentSideLabel` compares the stored status, never the label.

Hand-edited until v0.60.0; generator since the v0.61.0 rebase (2026-12-16).
"""
import sys

edits = {
    'routes/trips/[id]/+page.svelte': [
        ("\tconst EXPENSE_CATEGORIES = ['lodging', 'transport', 'food', 'activities', 'other'] as const;\n",
         "\tconst EXPENSE_CATEGORIES = ['lodging', 'transport', 'food', 'activities', 'other'] as const;\n"
         "\t// roamarr-de: German display names; the keys stay the stored values\n"
         "\tconst EXPENSE_CATEGORY_DE: Record<string, string> = { lodging: 'Unterkunft', transport: 'Transport', food: 'Essen', activities: 'Aktivitäten', other: 'Sonstiges' };\n"),
        ("\t\t\treturn { category: cat, amount, label: cat.replace('_', ' ').replace(/\\b\\w/g, (l) => l.toUpperCase()) };\n",
         "\t\t\treturn { category: cat, amount, label: EXPENSE_CATEGORY_DE[cat] ?? cat.replace('_', ' ').replace(/\\b\\w/g, (l) => l.toUpperCase()) };\n"),
    ],
    'lib/segmentPayment.ts': [
        ("export function paymentStatusLabel(statusValue: string | null | undefined): string | null {\n"
         "\tif (!statusValue) return null;\n"
         "\treturn statusValue.replaceAll('_', ' ').replace(/\\b\\w/g, (m) => m.toUpperCase());\n",
         "// roamarr-de: German display names; the keys stay the stored values\n"
         "const PAYMENT_STATUS_DE: Record<string, string> = { quoted: 'Angebot erhalten', deposit_paid: 'Anzahlung geleistet', fully_paid: 'Vollständig bezahlt', refunded: 'Erstattet' };\n"
         "\n"
         "export function paymentStatusLabel(statusValue: string | null | undefined): string | null {\n"
         "\tif (!statusValue) return null;\n"
         "\treturn PAYMENT_STATUS_DE[statusValue] ?? statusValue.replaceAll('_', ' ').replace(/\\b\\w/g, (m) => m.toUpperCase());\n"),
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
