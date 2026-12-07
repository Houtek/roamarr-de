"""Build patch 0016: inline segment edit form fixes (behaviour, all locales; release 2, 2026-12-07).

Run inside src/ with 0001-0015 applied. Every anchor must occur exactly once, or this exits non-zero.

1. Save stores the change but the form stayed open, and Cancel then asked to discard the already-saved change:
   the update action redirects to the same trip page, the page only cleared `editingId` in onCancel, and the
   form's isDirty was never reset. Now: on a successful save (redirect/success) reset isDirty and call the new
   onSaved prop; the trip page closes the form there.
2. Kit MINIMUM of the edit/add mismatch (user decision 2026-12-07; per-type edit forms are for upstream):
   phone (hotel), "from" (drive) and notes (all types) were only editable inside the raw stored-data JSON.
   They get real fields. The fields have no name (not posted on their own); at submit their values are merged
   into detailsJson (empty field = key removed, all other keys kept). If the raw JSON textarea holds invalid
   JSON, nothing is merged and the server reports the JSON error as before.
"""
import sys

F = 'lib/components/segments/SegmentEditForm.svelte'

edits = {
    F: [
        ("\t\tdocuments = [],\n\t\tonCancel\n\t}: {",
         "\t\tdocuments = [],\n\t\tonCancel,\n\t\tonSaved\n\t}: {"),
        ("\t\tonCancel: () => void;\n\t} = $props();",
         "\t\tonCancel: () => void;\n\t\tonSaved?: () => void;\n\t} = $props();"),
        ("\tlet isDirty = $state(false);\n\tlet submitting = $state(false);\n",
         "\tlet isDirty = $state(false);\n\tlet submitting = $state(false);\n\n"
         "\t// kit: stored detail keys that get real fields (merged into detailsJson at submit)\n"
         "\tfunction detailValue(key: string): string {\n"
         "\t\ttry {\n"
         "\t\t\tconst parsed = JSON.parse(s.detailsJson ?? '');\n"
         "\t\t\tconst value = parsed && typeof parsed === 'object' && !Array.isArray(parsed) ? parsed[key] : undefined;\n"
         "\t\t\treturn typeof value === 'string' ? value : '';\n"
         "\t\t} catch {\n"
         "\t\t\treturn '';\n"
         "\t\t}\n"
         "\t}\n\n"
         "\tfunction mergeDetailFields(formData: FormData, formElement: HTMLFormElement) {\n"
         "\t\tconst fields = formElement.querySelectorAll<HTMLInputElement | HTMLTextAreaElement>('[data-detail-key]');\n"
         "\t\tif (!fields.length) return;\n"
         "\t\tlet details: Record<string, unknown> = {};\n"
         "\t\tconst raw = String(formData.get('detailsJson') ?? '').trim();\n"
         "\t\tif (raw) {\n"
         "\t\t\ttry {\n"
         "\t\t\t\tconst parsed = JSON.parse(raw);\n"
         "\t\t\t\tif (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return;\n"
         "\t\t\t\tdetails = parsed;\n"
         "\t\t\t} catch {\n"
         "\t\t\t\treturn; // invalid JSON: leave it to the server's validation message\n"
         "\t\t\t}\n"
         "\t\t}\n"
         "\t\tfor (const field of fields) {\n"
         "\t\t\tconst key = field.dataset.detailKey!;\n"
         "\t\t\tconst value = field.value.trim();\n"
         "\t\t\tif (value) details[key] = value;\n"
         "\t\t\telse delete details[key];\n"
         "\t\t}\n"
         "\t\tformData.set('detailsJson', Object.keys(details).length ? JSON.stringify(details) : '');\n"
         "\t}\n"),
        ("\tuse:enhance={() => {\n\t\tsubmitting = true;\n\t\treturn async ({ update }) => {\n\t\t\tawait update();\n\t\t\tsubmitting = false;\n\t\t};\n\t}}",
         "\tuse:enhance={({ formData, formElement }) => {\n"
         "\t\tsubmitting = true;\n"
         "\t\tmergeDetailFields(formData, formElement);\n"
         "\t\treturn async ({ update, result }) => {\n"
         "\t\t\tawait update();\n"
         "\t\t\tsubmitting = false;\n"
         "\t\t\tif (result.type === 'redirect' || result.type === 'success') {\n"
         "\t\t\t\tisDirty = false;\n"
         "\t\t\t\tonSaved?.();\n"
         "\t\t\t}\n"
         "\t\t};\n"
         "\t}}"),
        ("\t<TextField\n\t\tname=\"location\"\n",
         "\t{#if s.type === 'directions'}<TextField name=\"\" id={fid('detail-from')} label={m.directions_from_label()} value={detailValue('from')} data-detail-key=\"from\" class=\"sm:col-span-2\" />{/if}\n"
         "\t<TextField\n\t\tname=\"location\"\n"),
        ("\t<details class=\"subpanel sm:col-span-2\" open={Boolean(errors.detailsJson)}>",
         "\t{#if hotel}<TextField name=\"\" id={fid('detail-phone')} label={m.hotel_phone_label()} value={detailValue('phone')} data-detail-key=\"phone\" class=\"sm:col-span-2\" />{/if}\n"
         "\t<TextAreaField name=\"\" id={fid('detail-notes')} label={m.plan_notes_label()} value={detailValue('notes')} rows={3} data-detail-key=\"notes\" class=\"sm:col-span-2\" />\n"
         "\t<details class=\"subpanel sm:col-span-2\" open={Boolean(errors.detailsJson)}>"),
    ],
    'routes/trips/[id]/+page.svelte': [
        ("onCancel={() => (editingId = null)}", "onCancel={() => (editingId = null)} onSaved={() => (editingId = null)}"),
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
