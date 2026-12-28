# roamarr-de

A German UI for [Roamarr](https://github.com/visorcraft/Roamarr), applied at build time. This is a personal, unofficial translation kit and not a fork: upstream source is untouched in git. The translation is applied to a pinned upstream commit right before `npm run build`.

## How it works

- `scripts/extract.mjs` parses every `.svelte` component with the Svelte compiler and collects visible text nodes plus display attributes (`placeholder`, `title`, `aria-label`, `alt`, `label`, `aria-description`). The result is `strings.en.json`.
- `de.json` maps the whitespace-normalized English string to German. A key of the form `<file relative to src>::<text>` overrides the plain key for that one component, for short fragments whose German depends on context (e.g. `on` is `am` before a date but `für` before a path).
- `scripts/merge-chunks.mjs` validates translator output before it lands in `de.json`. It hard-fails on markup characters, entity drift, surrounding whitespace or key/order mismatches, and warns on formal address and colon drift.
- `expected-test-failures.txt` lists upstream tests that assert English wording; `compare-tests.mjs` tolerates exactly those and nothing else.
- `scripts/apply.mjs` replaces those strings in place, using the compiler's exact source offsets, so code, CSS classes and expressions cannot be touched. It then re-parses every patched file and exits 1 if the syntax tree differs from the original in anything but text. A translation containing `{`, `<` or similar markup therefore fails the build instead of changing behaviour.
- Strings missing from `de.json` stay English. After an upstream bump, changed strings fall back to English and are listed in `untranslated.json`, and keys no longer found in the source are reported as stale.

## Code patches

Patches form a **series**: each one is generated on top of the previous ones, so they must be applied in numeric order (`build-de.sh` does that). Some text can't be translated by the table because it lives in script code or is also used as data. These get small, explicit patches in `patches/`, applied with `git apply` to the **pristine** upstream tree before the table runs. If upstream moves the patched lines, `git apply` fails and the build stops, instead of patching the wrong place.

- `0001-nav-labels.patch`: the sidebar (the profile tabs use Paraglide since upstream v0.60). Navigation labels are also the data keys (expand state, `{#each}` keys, `section.label === 'Plan'`), so the data stays English and only the five render sites look up a German display name in `src/lib/navDe.ts`. `scripts/check-nav.mjs` fails the build if upstream adds a label without a German name.
- `0002-scope-descriptions.patch`: German descriptions for the 71 OAuth/API-key scopes in `src/lib/oauthScopes.ts` (API keys page, security page, OAuth consent). Scope names like `segments:read` stay English; only the descriptions are display text.

- `0005-plurals.patch`: the 33 English suffix plurals (`{n} trip{n === 1 ? '' : 's'}`, `countr{y|ies}`, `' and '` joins) rewritten as complete German sentences with a `pl(n, singular, plural)` helper and correct case ("in 3 Tagen", "mit 5 Reiseabschnitten") and word order ("3 Orte importieren"). The fragments these sentences used to consist of are removed from `de.json`.
- `0007-country-names.patch`: country names from the ISO code via `Intl.DisplayNames('de')` ("Vereinigtes Königreich"), sorted German-alphabetically. Lookups use the code; the name is display and search, so search works in German too.
- `0008-visited-places.patch`: the shared visited countries / U.S. states page, which inserts English nouns into sentences at runtime. Nouns and the sentences around them become German (case and gender: "26 von 249 Ländern").
- `0003-derived-labels.patch`: expense categories (trip page) and payment statuses (`lib/segmentPayment.ts` since v0.61.0), whose labels upstream computes by capitalizing the stored key (`lodging` → "Lodging"). The keys stay; a German map is consulted first.

- `0009-german-dates.patch`: German month/weekday names via Luxon's default locale (set in a small module imported by `dateFormat.ts`, the root layout and `hooks.server.ts`); `Intl` `en-US` → `de-DE`; German order on the trip page ("29. Juli 2026", 24-hour time); the usual German formats (`dd.MM.yyyy`, `d. MMMM yyyy`) added as selectable options with their real rendered samples. Nothing parses dates with Luxon, so the locale is display-only.
- `0010-grid-status-labels.patch`: status labels inside HTML string literals of grid cell formatters (`html('<span …>Active</span>')`), e.g. users, job history (the reminders badges moved to the catalog in upstream v0.62.0).

- `0012-enum-labels.patch`: stored enum keys that upstream prints raw and styles with CSS `capitalize` (`lodging`, `adult`, `private`, `not_going` …): budget/expense categories, traveller categories, visibility badges, document types, attendee and reminder status (mail-hold status is Paraglide since upstream v0.60). A `deEnum(kind, key)` lookup renders German; keys stay unchanged. The patch also drops `capitalize` from every element that renders `deEnum()`: the German names are already cased, and `capitalize` would upper-case each word and the letter after a gender star ("Erwachsene*R"); the generator asserts none is left.

- `0013-label-keys-and-display.patch`: comparisons that must survive translation (the segment notes row was matched by its label `'Notes'`, which the kit translates, so notes never rendered Markdown; the payment-card row likewise), missing detail labels, view switcher names, small display fixes.

Behaviour fixes from the v0.60.0 test-instance click-through (2026-12-07; all locales, upstream candidates):

- `0015-trip-page-display.patch`: notes/to-dos without place or time, hotel check-out / rental drop-off on the timeline row, Google Maps route link for drives.
- `0016-segment-edit-form.patch`: the inline edit form closes after saving; phone, from and notes as real fields.
- `0017-fresh-install-defaults.patch`: new instances start with EUR and German date formats, and switch maps on after setup (same steps as the admin button, in the background, with an admin notification either way).
- `0019-admin1-german-names.patch`: German names for the states of Germany and Austria and the cantons of Switzerland (GeoNames lists them in English: Bavaria, Vienna, Zurich), display only; state field label "Bundesland / Region". Other countries keep the GeoNames names.
- `0023-unreachable-strings.patch`: two display strings no table can reach: the job-history "Auto-backup paused (backoff)" (a plain `push` argument) and the backup delete confirm (a `message` attribute mixing text and `{backup.name}`).

`scripts/check-label-compares.mjs` (run by `build-de.sh` after the patches) fails the build when code compares a string literal that `de.script.json` / `de.expr.json` translate, in any file. Allowed exceptions are listed in the script with their reason.

Retired at the v0.60.0 rebase (2026-12-06): `0004` grid footer (upstream localizes it via Paraglide `m.grid_table_*`) and the behaviour fixes `0013`-`0016` (default/per-page titles, notice contrast, theme scheme, actions menu), which upstream merged as visorcraft/Roamarr#13-#19.

Retired at the v0.62.2 rebase (2026-12-28), now in upstream's catalog (visorcraft/Roamarr#34-#36, v0.62.0): the reminders parts of `0010` (status badges) and `0023` (delete confirm), plus the matching table entries; their German is in `messages.de.json`.

Retired at the v0.61.0 rebase (2026-12-16), now upstream: `0014` date defaults (upstream `endDateFollowsStart` + `optionalEndDateTime`, visorcraft/Roamarr#27; upstream fills an empty end date when the field gets focus, the kit filled it when the form opened), `0018` timestamps in the user time zone (#23), `0020` actions button over the map header (#22), `0021` globe chip (#21), `0022` space before an `{#if}` block (#28, #33), the globe texture URL in `0017` (#20), and the payment-badge parts of `0015` (migration 0019 drops the `quoted` column default and clears legacy default quotes; `segmentSideLabel` reads the booked checkbox).

## Paraglide messages (`messages.de.json`)

Since v0.45 upstream moves UI text into Paraglide JS messages (`messages/en.json`, 603 keys at v0.62.2) as part of its i18n work (issue visorcraft/Roamarr#3). Those strings are no longer literals, so the tables can't reach them. `messages.de.json` holds German for every key; `scripts/messages-de.mjs` (last step of `build-de.sh`) writes it to `messages/de.json`, checks each message keeps the same `{placeholders}`, and fills a key the kit lacks with its English text (reported, never an empty message). It then makes German the base locale and the only strategy (`['baseLocale']`), so every visitor gets German whatever the browser language, as with the rest of the kit; English stays compiled as a second locale. Most of the catalogue was seeded from the tables' existing German for the same English text; once upstream ships its own `de.json` (stage 3 of #3) this file can become the upstream contribution.

## Value-position strings (`de.expr.json`)

Literals that aren't object properties but still end up on screen: conditional branches (`mcpPage ? 'MCP Clients' : 'Security'`), fallbacks (`name ?? 'Unnamed passkey'`), `return 'X'` and `{'X'}` in markup. Reviewed per file the same way (display only). Stays English on purpose: "Imported trip" / "Imported itinerary" (stored as trip/segment names and fuzzy-matched on later imports), "Trip owner" (stored), "You" (a data name in expense settlements). Applied by `apply-script.mjs … expr`.

## Script strings (`de.script.json`)

String literals in script code (`label: 'Notes'`, `fail(400, { error: '…' })`, default place categories) are translated by `scripts/apply-script.mjs`. Every entry was reviewed per file as **display-only**: shown to a human, and never compared, used as a key, persisted as identity or returned to a programmatic client. Kept English on purpose: MCP tool descriptions and errors (for AI clients), route files under `routes/api/` (JSON API errors), brand names (map providers, themed theme names), and seed data inside database migrations. The applier only touches literals that are property values, re-parses each file and refuses to write anything if the structure changed or if any entry didn't match.

`de.expr.json` (mode `expr`) also covers, since v0.60.0: plain assignments (`deleteError = '…'`, `errors.oldPassword = '…'`), variable initializers (`const message = '…'` before `v.addError(field, message)`, since v0.61.0), the message argument of `x.addError(field, '…')`, SvelteKit `error(status, '…')`, `saveSettingsOrFail(…, '…')`, `parseDate(value, label)` and `new <Name>Error('…')`, and the last argument after an inline callback (`save(() => {…}, 'Failed to save …')`). Other call arguments stay out of reach whatever the table says. Messages in shared `lib/server/*` modules are translated (as since v0.4x: passkeys, users, places, …), so the mobile JSON API (`/api/mobile/*`) returns them in German too. Kept English on purpose here as well: `lib/server/repositories/profileRepo.ts` (shared with the REST API), the register page's `case '…':` labels (compared), the boot-time `ROAMARR_SECRET` error.

**After an upstream bump**, the markup report (`untranslated.json`) can't see new script text. `scripts/scan-script-en.py <patched>/src [out.json]` lists English-looking literals in script code (heuristic: capitalized, 3+ words, English UI words, no logs or `throw new Error` internals); diff its output for the old and the new patched tree to find what's new. `scripts/scan-markup-templates.py <patched>/src` does the same for template literals inside Svelte markup (`message={`Delete ${x}? …`}`), which neither the markup report nor the script scan sees. Each new entry is checked to occur once in non-test source (a literal also used elsewhere may be compared).

## Template literals (`de.templates.json`)

Template literals with interpolations (`` `Delete category ${c.name}?` ``) are translated by `scripts/templates.mjs` (150 reviewed entries). Keys replace each `${expr}` with `${0}`, `${1}`, … in source order; the German text must use every placeholder exactly once and may reorder them. Covers Svelte `<script>` blocks, markup expressions and `.ts` modules. Applied last by `build-de.sh`; like the other appliers it is atomic and re-parses each file. `node scripts/templates.mjs extract <src>` lists candidates, but skips short literals (`` `Weather ${n}` ``, `` `${n} sessions` ``) and can't parse raw upstream TypeScript. After every build, run `scripts/scan-template-en.py <patched>/src` as well: it lists template literals in Svelte files whose text still looks English (URL paths, element ids and grid.js load errors filtered out). Check each hit in context before adding it. `scripts/scan-branch-en.py <patched>/src` does the same for quoted literals inside Svelte markup expressions (`{cond ? 'A' : 'B'}`, `{x ?? 'C'}`), which `de.expr.json` reaches as branches and fallbacks; it flags a literal when every word is in the English word list (`/usr/share/dict/american-english`, package `wamerican`). Known leftovers: the admin database-maintenance sentences.

## Usage

```bash
npm ci
node scripts/extract.mjs <roamarr>/src > strings.en.json   # on a pristine tree
I18N_REPORT=untranslated.json scripts/build-de.sh <roamarr>  # patches, nav check, tables, Paraglide messages
```

`UPSTREAM_REF` holds the upstream commit the table is maintained against.

## CI

Every push runs the upstream test suite twice, unpatched (baseline) and patched, plus build and `svelte-check` on the patched tree. `scripts/compare-tests.mjs` fails the run only for tests that fail *after* patching but not before, so pre-existing or environment-dependent failures don't mask real regressions.

A third run applies a marker table (every extracted string replaced by a scrambled `«…»` placeholder) and reports, informationally, which upstream tests assert English wording. The workflow is `.github/workflows/ci.yml`.

`.github/workflows/dep-bumps.yml` is run by hand to check dependency bumps (security fixes on top of upstream's lockfile) against upstream's own tests. Give it `npm pkg set` arguments, e.g. `gh workflow run dep-bumps.yml -f bumps="dependencies.maplibre-gl=6.4.1 overrides.fast-uri=3.1.8"`. It runs the unpatched suite as-is and with the bumps in parallel and fails on any test that fails only with the bumps. The kit is not applied, so the result isolates the bumps.

## Translation style

- Informal "du", modern German software style. Buttons use the infinitive ("Speichern").
- Gender-inclusive person nouns (user decision 2026-11-16): gender star, with articles and adjectives to match ("Benutzer*in", "Benutzer*innen", "der*die Administrator*in", "eine*n aktive*n Roamarr-Benutzer*in", "Erwachsene*r"); "Teilnehmende" for attendees. Compounds stay unchanged ("Benutzername", "Administratorkonto", "Absenderadresse"; "Benutzerdefiniert" means "custom", not a person).
- Glossary: Trip = Reise, Segment = Reiseabschnitt (short: Abschnitt), Stay = Unterkunft, Share = Freigabe/teilen, Notes = Notizen, Scopes (OAuth) = Berechtigungen.
- HTML entities (`&nbsp;`, `&middot;` ...) and product names stay as they are.

## Known limits

- **Sentences split around values or tags** are translated per fragment. Where German word order needs the parts in a different order, the fragment translation is a compromise.
- Dates are German via `0009-german-dates.patch`; which date *format* is used remains an admin setting.

## License

GPL-3.0-only, same as Roamarr.
