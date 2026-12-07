"""Build patch 0014: the end date follows the start date (behaviour, all locales; release 2, 2026-12-07).

Run inside src/ with 0001-0013 applied. Every anchor must occur exactly once, or this exits non-zero.

Upstream: two independent date inputs, so an empty end-date picker opens on today and the user can pick an end
before the start (the server then refuses it). New helper lib/dateFollowDe.ts, a Svelte action:
- `min` of the end date = the start date (picker opens there, earlier dates refused by the browser);
- when the start date changes and the end date is empty or earlier, the end date becomes the start date;
- `prefill`: also fill an empty end date on mount. Segment forms only (user decision 2026-12-07: the end date
  defaults to the start date, the end TIME stays empty).
Used on the shared segment date fields (drive, event, parking, standard plan) and on the trip new/edit forms
(those use TextField, which cannot take an action, so the action sits on the <form>).

Server side (lib/server/segmentAdd.ts): an end date without an end time becomes <date>T00:00, and segments.ts
refuses an end before the start, so a pre-filled same-day end date with no time would break every save. Rule:
end date == start date and no end time -> no end (exactly what an empty end date meant before).

Also: Firefox calendar icon fix in lib/pickerInput.ts (see the entry below).
"""
import sys

HELPER = '''/**
 * Kit (roamarr-de): keep an end-date input in step with its start date.
 * - `min` of the end date = the start date (the picker opens there; earlier dates are refused).
 * - When the start date changes and the end date is empty or earlier, the end date becomes the start date.
 * - `prefill`: also fill an empty end date on mount (segment forms).
 * Put it on the end-date <input>, or on a <form> holding inputs named startDate and endDate.
 */
export function followStartDate(node: HTMLElement, opts: { prefill?: boolean } = {}) {
	const form = node instanceof HTMLFormElement ? node : (node as HTMLInputElement).form;
	const end = node instanceof HTMLInputElement ? node : form?.querySelector<HTMLInputElement>('input[name="endDate"]');
	const start = form?.querySelector<HTMLInputElement>('input[name="startDate"]');
	if (!start || !end) return {};
	const sync = (fill: boolean) => {
		end.min = start.value;
		if (fill && start.value && (!end.value || end.value < start.value)) end.value = start.value;
	};
	sync(Boolean(opts.prefill));
	const onChange = () => sync(true);
	start.addEventListener('change', onChange);
	return {
		destroy() {
			start.removeEventListener('change', onChange);
		}
	};
}
'''

edits = {
    'lib/components/segments/DateTimeRangeFields.svelte': [
        ("\timport TimezoneSelect from '$lib/components/TimezoneSelect.svelte';\n",
         "\timport TimezoneSelect from '$lib/components/TimezoneSelect.svelte';\n"
         "\timport { followStartDate } from '$lib/dateFollowDe';\n"),
        ('\t\t\tname="endDate"\n\t\t\ttype="date"\n',
         '\t\t\tname="endDate"\n\t\t\ttype="date"\n\t\t\tuse:followStartDate={{ prefill: true }}\n'),
    ],
    'routes/trips/new/+page.svelte': [
        ('<form method="POST" class="grid gap-4 sm:grid-cols-2" use:enhance=',
         '<form method="POST" class="grid gap-4 sm:grid-cols-2" use:followStartDate use:enhance='),
    ],
    'routes/trips/[id]/edit/+page.svelte': [
        ('<form method="POST" action="?/save" class="grid gap-4 sm:grid-cols-2" use:enhance=',
         '<form method="POST" action="?/save" class="grid gap-4 sm:grid-cols-2" use:followStartDate use:enhance='),
    ],
    # Firefox calendar icon (user test 2026-12-07 on roamarr-test: with this handler blocked, the icon opens
    # Firefox's picker). Firefox opens its own picker from the icon and showPicker() on the same click closed
    # it again, so the icon did nothing. Leave icon clicks to Firefox; clicks elsewhere still call showPicker().
    'lib/pickerInput.ts': [
        ("const PICKER_TYPES = new Set(['date', 'datetime-local', 'time']);\n",
         "const PICKER_TYPES = new Set(['date', 'datetime-local', 'time']);\n"
         "// kit: Firefox's own calendar icon (right edge of date fields) opens the picker natively\n"
         "const FIREFOX_ICON_ZONE_PX = 40;\n"
         "const isFirefox = () => typeof navigator !== 'undefined' && navigator.userAgent.includes('Firefox');\n"),
        ("\t\tif (target.disabled || target.readOnly) return;\n",
         "\t\tif (target.disabled || target.readOnly) return;\n"
         "\t\tif (\n"
         "\t\t\tisFirefox() &&\n"
         "\t\t\ttarget.type !== 'time' &&\n"
         "\t\t\tevent instanceof MouseEvent &&\n"
         "\t\t\tevent.clientX >= target.getBoundingClientRect().right - FIREFOX_ICON_ZONE_PX\n"
         "\t\t)\n"
         "\t\t\treturn;\n"),
    ],
    'lib/server/segmentAdd.ts': [
        ("\tif (!endDate) return undefined;\n\treturn v.dateTime(combineDateTime(endDate, endTime), 'endAt');",
         "\tif (!endDate) return undefined;\n"
         "\t// kit: the form pre-fills the end date with the start date; same day without an end time = no end\n"
         "\tconst startDateRaw = f.get('startDate');\n"
         "\tif (!endTime && typeof startDateRaw === 'string' && startDateRaw.trim() === endDate) return undefined;\n"
         "\treturn v.dateTime(combineDateTime(endDate, endTime), 'endAt');"),
    ],
}

# the two trip pages need the import too: add it after their first import line
for page in ('routes/trips/new/+page.svelte', 'routes/trips/[id]/edit/+page.svelte'):
    edits[page].append(("<script lang=\"ts\">\n", "<script lang=\"ts\">\n\timport { followStartDate } from '$lib/dateFollowDe';\n"))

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
open('lib/dateFollowDe.ts', 'w', encoding='utf-8').write(HELPER)
sys.exit(1 if bad else 0)
