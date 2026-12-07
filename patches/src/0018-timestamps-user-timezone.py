"""Build patch 0018: show event timestamps in the user's time zone, not UTC (release 2, 2026-12-07).

Run inside src/ with 0001-0017 applied. Every anchor must occur exactly once, or this exits non-zero.

Upstream bug: `useDateFormat().formatDateTime` (lib/dateFormatContext.svelte.ts) passes the caller's `timeZone`
through to `lib/dateFormat.ts`, which falls back to UTC (`setZone(opts.timeZone ?? 'utc')`). About 28 call sites
pass no zone: notifications, sessions, audit log, backups, reminder "fired at", maps import times, mail polling,
loyalty balance date, medication times, trip "updated" date (whose same-day branch "heute um HH:mm" already used
the browser zone, so one function showed two zones). Found on roamarr-test 2026-12-07: a notification created
at 14:52 Berlin time showed 13:52.

All those values are UTC instants (`nowIso()` = `DateTime.utc().toISO()`; medication wall times are converted
to UTC on save), so converting them for display is correct. Fix: the root layout passes the zone (the user's
profile time zone, else the instance default, else UTC) into the date-format context, and `formatDateTime`
uses it when the caller gives none. Callers that pass their own zone (segment times in the segment's zone)
are unchanged. `formatTime` keeps its explicit-zone API.
"""
import sys

edits = {
    'routes/+layout.server.ts': [
        ("\t\t\ttimeFormat: '24h' as const,\n\t\t\tflash: locals.flash,\n\t\t\tunreadCount: 0\n",
         "\t\t\ttimeFormat: '24h' as const,\n\t\t\ttimeZone: 'UTC',\n\t\t\tflash: locals.flash,\n\t\t\tunreadCount: 0\n"),
        ("\t\ttimeFormat: locals.user?.timeFormat ?? '24h',\n\t\tflash: locals.flash,\n\t\tunreadCount\n",
         "\t\ttimeFormat: locals.user?.timeFormat ?? '24h',\n"
         "\t\t// kit: event timestamps are UTC instants; show them in the user's zone (else the instance default)\n"
         "\t\ttimeZone: locals.user?.timezone || s.defaultTimezone || 'UTC',\n"
         "\t\tflash: locals.flash,\n\t\tunreadCount\n"),
    ],
    'routes/+layout.svelte': [
        ("\t\tget timeFormat() {\n\t\t\treturn data.timeFormat;\n\t\t}\n\t});\n",
         "\t\tget timeFormat() {\n\t\t\treturn data.timeFormat;\n\t\t},\n"
         "\t\tget timeZone() {\n\t\t\treturn data.timeZone;\n\t\t}\n\t});\n"),
    ],
    'lib/dateFormatContext.svelte.ts': [
        ("\treadonly timeFormat: '12h' | '24h';\n}\n",
         "\treadonly timeFormat: '12h' | '24h';\n"
         "\t/** Kit: zone for event timestamps when the caller passes none (user's profile zone). */\n"
         "\treadonly timeZone?: string;\n}\n"),
        ("\t\t\t\ttimeZone: opts?.timeZone\n\t\t\t}),\n",
         "\t\t\t\ttimeZone: opts?.timeZone ?? ctx.timeZone\n\t\t\t}),\n"),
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
