# Patch generators

The `.patch` files one level up form an ordered series. Each was generated against upstream at `UPSTREAM_REF` **plus all lower-numbered patches**. After an upstream bump, a patch that no longer applies can be regenerated from its script instead of by hand:

```bash
git clone https://github.com/visorcraft/Roamarr.git up && git -C up checkout --detach "$(cat UPSTREAM_REF)"
for p in patches/000[1-4]-*.patch; do git -C up apply "$p"; done   # everything below the one to rebuild
git -C up add -A && git -C up commit -qm base
(cd up/src && python3 ../../patches/src/0005-plurals.py)
git -C up add -A && git -C up diff --cached --output=patches/0005-plurals.patch
```

`scripts/regen-patch.sh <NNNN> <local-upstream-clone> <new-scratch-dir>` does all of that in one step.

Every script asserts that each exact upstream snippet it rewrites is still present, so an upstream change fails loudly rather than being skipped.

| Patch | Generator |
|---|---|
| 0001 nav labels | none yet: the diff is small (import + 5 render sites + `src/lib/navDe.ts`); edit by hand |
| 0002 scope descriptions | `0002-scope-descriptions.py lib/oauthScopes.ts` (takes the file path, relative to `src/`; `regen-patch.sh` can't pass it, run it by hand) |
| 0003 derived labels | none yet: 3 one-line edits in `src/routes/trips/[id]/+page.svelte` |
| 0005 plurals | `0005-plurals.py` |
| 0007 country names | `0007-country-names.py` |
| 0008 visited places | `0008-visited-places.py` |
| 0009 German dates | `0009-german-dates.py` |
| 0010 grid status labels | `0010-grid-status-labels.py` |
| 0012 enum labels | `0012-enum-labels.py` |
| 0013 label keys + display fixes | `0013-label-keys-and-display.py` |
| 0014 date defaults | `0014-date-defaults.py` |
| 0015 trip page display | `0015-trip-page-display.py` |
| 0016 segment edit form | `0016-segment-edit-form.py` |
| 0017 fresh-install defaults | `0017-fresh-install-defaults.py` |
| 0018 timestamps in the user time zone | `0018-timestamps-user-timezone.py` |
| 0019 German state/canton names | `0019-admin1-german-names.py` |
| 0020 readable actions button over the trip map | `0020-map-hero-actions-button.py` |
| 0022 block leading space | `0022-block-leading-space.py` |
