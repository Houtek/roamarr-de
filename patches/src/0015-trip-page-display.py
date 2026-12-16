"""Build patch 0015: trip page display fixes (behaviour, all locales; release 2, 2026-12-07).

Run inside src/ with 0001-0013 applied. Every anchor must occur exactly once, or this exits non-zero.
Display only: no stored data changes.

1.-2. (retired at the v0.61.0 rebase) Payment badge on cost-free segments and the ignored booked checkbox:
   upstream v0.61.0 fixed both. Migration 0019 drops the `quoted` column default and clears legacy default quotes
   (no due date, no card), and lib/segmentPayment.ts `segmentSideLabel` reads the booked checkbox ("Booked").
3. Notes and to-dos: no "Location not set" line when no place was given, and no 00:00 when no time was
   entered (upstream stores an untimed segment as local midnight, see isUntimedSegment).
4. Hotel check-out / rental car drop-off appears on the timeline row (was only in the details panel).
5. Drives: "Route in Google Maps" link in the details tab (destination = the "to" field, origin = the "from"
   detail if set; otherwise Google uses the current location). A plain link: nothing is sent until clicked.
Labels are English (upstream candidates); German via the tables (de.json link label; the trip page's expr
entries already cover 'Check-out'/'Drop-off').
"""
import sys

P = 'routes/trips/[id]/+page.svelte'

ROUTE_HELPER = '''/**
 * Kit (roamarr-de): Google Maps route-planning link for a drive (directions segment).
 * https://developers.google.com/maps/documentation/urls/get-started#directions-action
 */
export function googleMapsRouteUrl(destination: string, origin?: unknown): string {
	const params = new URLSearchParams({ api: '1', destination: destination.trim() });
	if (typeof origin === 'string' && origin.trim()) params.set('origin', origin.trim());
	return `https://www.google.com/maps/dir/?${params}`;
}
'''

edits = {P: [
    # imports
    ("\timport { DateTime } from 'luxon';\n",
     "\timport { DateTime } from 'luxon';\n"
     "\timport { isUntimedSegment } from '$lib/segmentDay';\n"
     "\timport { googleMapsRouteUrl } from '$lib/routeLinkDe';\n"),
    # 3: helper for the untimed notes/to-dos below (the payment-badge edits of points 1-2 are gone, see the docstring)
    ("\tfunction segmentSubtitle(segment: SegmentRow) {\n",
     "\tfunction hideUntimedTime(segment: SegmentRow) {\n"
     "\t\treturn (segment.type === 'note' || segment.type === 'todo') && isUntimedSegment(segment.startAt ?? null, segment.startTz);\n"
     "\t}\n\n"
     "\tfunction segmentSubtitle(segment: SegmentRow) {\n"),
    # 3: location line for notes/to-dos
    ("\t\tconst { place, address } = segmentPlaceLines(segment);\n\t\tif (place && address) return `${place} · ${address}`;",
     "\t\tconst { place, address } = segmentPlaceLines(segment);\n"
     "\t\tif (!place && !address) return ''; // kit: notes/to-dos without a place\n"
     "\t\tif (place && address) return `${place} · ${address}`;"),
    ("\t\tif (address) return { place: null, address };\n\t\treturn { place: 'Location not set', address: null };",
     "\t\tif (address) return { place: null, address };\n"
     "\t\tif (segment.type === 'note' || segment.type === 'todo') return { place: null, address: null };\n"
     "\t\treturn { place: 'Location not set', address: null };"),
    ("<p class=\"trip-modern-segment-subtitle\">{segmentSubtitle(s)}</p>",
     "{#if segmentSubtitle(s)}<p class=\"trip-modern-segment-subtitle\">{segmentSubtitle(s)}</p>{/if}"),
    # 3: time column
    ("<div class=\"trip-modern-time-main\">{formatTime(s.startAt, s.startTz ?? 'UTC')}</div>",
     "<div class=\"trip-modern-time-main\">{hideUntimedTime(s) ? '' : formatTime(s.startAt, s.startTz ?? 'UTC')}</div>"),
    # 3: details tab date row: date only for an untimed note/to-do (user report 2026-12-07: showed "· 00:00")
    ("value: `${formatDate(local.toISODate()!)} · ${formatTime(segment.startAt, segment.startTz ?? 'UTC')}` });",
     "value: hideUntimedTime(segment) ? formatDate(local.toISODate()!) : `${formatDate(local.toISODate()!)} · ${formatTime(segment.startAt, segment.startTz ?? 'UTC')}` });"),
    # 4: check-out / drop-off on the timeline row
    ("\t\tif (card) items.push({ icon: 'card', value: `${card.nickname}${card.last4 ? ` ····${card.last4}` : ''}` });\n\t\treturn items;",
     "\t\tif (card) items.push({ icon: 'card', value: `${card.nickname}${card.last4 ? ` ····${card.last4}` : ''}` });\n"
     "\t\t// kit: check-out / drop-off on the row itself (upstream shows it only in the details panel)\n"
     "\t\tif ((segment.type === 'hotel' || usesPickupDropoff(segment.type)) && segment.endAt) {\n"
     "\t\t\tconst endTz = segment.endTz ?? segment.startTz ?? 'UTC';\n"
     "\t\t\tconst end = DateTime.fromISO(segment.endAt, { zone: 'utc' }).setZone(endTz);\n"
     "\t\t\titems.push({ icon: 'reminder', value: `${segment.type === 'hotel' ? 'Check-out' : 'Drop-off'} ${end.toFormat('ccc dd.MM.')} ${formatTime(segment.endAt, endTz)}` });\n"
     "\t\t}\n"
     "\t\treturn items;"),
    # 5: route link
    ("\tconst selectedNotesRows = $derived(segmentNotesRows(selectedDetailsPayload));\n",
     "\tconst selectedNotesRows = $derived(segmentNotesRows(selectedDetailsPayload));\n"
     "\tconst selectedRouteUrl = $derived(\n"
     "\t\tselectedSegment?.type === 'directions' && selectedSegment.location?.trim()\n"
     "\t\t\t? googleMapsRouteUrl(selectedSegment.location, selectedDetailsPayload.from)\n"
     "\t\t\t: null\n"
     "\t);\n"),
    ("{/if}{/each}</div>{:else if segmentPanelTab === 'travelers'}",
     "{/if}{/each}</div>{#if selectedRouteUrl}<a class=\"btn btn-secondary btn-sm mt-3\" href={selectedRouteUrl} target=\"_blank\" rel=\"noopener noreferrer\"><Icon name=\"location\" class=\"h-4 w-4\" />Plan route in Google Maps</a>{/if}{:else if segmentPanelTab === 'travelers'}"),
]}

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
open('lib/routeLinkDe.ts', 'w', encoding='utf-8').write(ROUTE_HELPER)
sys.exit(1 if bad else 0)
