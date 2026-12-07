"""Build patch 0017: German fresh-install defaults, maps on after setup (release 2, 2026-12-07).

Run inside src/ with 0001-0016 applied. Every anchor must occur exactly once, or this exits non-zero.
Only a NEW instance is affected: the settings row is created once from HARDCODED_DEFAULTS (existing rows,
e.g. prod, keep their values). The DB schema's staticDefault()s stay: they only fill columns that a
migration adds, and changing them would touch the migrations.

1. lib/server/repositories/settingsRepo.ts HARDCODED_DEFAULTS: currency EUR (the setup admin inherits it),
   date format dd.MM.yyyy, date-time format dd.MM.yyyy HH:mm (both are options of patch 0009 / upstream's
   DATE_FORMAT_OPTIONS). maps_enabled stays false here on purpose, see 2.
2. Maps on (user decision 2026-12-07). Upstream's "Enable maps" button first downloads the GeoNames cities and
   the globe texture, then sets the flag; the flag alone gives an empty city search and no globe. So the setup
   action starts the same steps in the background after the admin account exists (the setup page does not
   wait for the download). The admin is told either way by an in-app notification (plus e-mail/webhook if
   configured): success, or the failure reason with a link to the maps settings, where the button retries.
   User requirement 2026-12-07: no silent failure. Skipped under vitest (no downloads in the test suite).
"""
import sys

HELPER = '''import { getMapSettings, updateSettings } from '$lib/server/settings';
import { importMapTexture, hasMapTexture } from '$lib/server/mapsAssets';
import { importCitiesFromUrl } from '$lib/server/geonames';
import { logAudit } from '$lib/server/audit';
import { deliver } from '$lib/server/notify';

/**
 * Kit (roamarr-de): switch maps on for a fresh install, exactly like the admin's "Enable maps" button
 * (download the GeoNames cities and the globe texture, then set the flag), in the background after setup.
 * The admin always gets a notification: maps ready, or why not and where to retry.
 */
export function enableMapsAfterSetup(adminId: number): void {
	if (process.env.VITEST) return;
	void (async () => {
		try {
			const before = getMapSettings();
			let imported = 0;
			if (before.cityCount === 0) ({ imported } = await importCitiesFromUrl());
			if (!hasMapTexture()) await importMapTexture();
			updateSettings({ mapsEnabled: true });
			logAudit(adminId, 'maps_enable', 'settings', 1, { citiesImported: imported, textureReady: hasMapTexture(), auto: 'setup' });
			await deliver(adminId, {
				title: 'Karten sind eingerichtet',
				body: `Die Karten wurden nach der Einrichtung automatisch aktiviert (${imported.toLocaleString('de-DE')} Städte importiert).`,
				link: '/general/maps',
				linkLabel: 'Karteneinstellungen'
			});
		} catch (e) {
			console.error('[roamarr-de] enabling maps after setup failed', e);
			const reason = (e instanceof Error ? e.message : String(e)).slice(0, 200);
			try {
				await deliver(adminId, {
					title: 'Karten konnten nicht eingerichtet werden',
					body: `Der Download der Kartendaten nach der Einrichtung ist fehlgeschlagen: ${reason}. Die Karten bleiben ausgeschaltet. Unter Konfiguration > Karten kannst du sie erneut aktivieren.`,
					link: '/general/maps',
					linkLabel: 'Karteneinstellungen'
				});
			} catch (e2) {
				console.error('[roamarr-de] could not notify the admin about the failed maps setup', e2);
			}
		}
	})();
}
'''

edits = {
    'lib/server/repositories/settingsRepo.ts': [
        ("\tdefault_currency: 'USD',\n\tdefault_date_format: 'yyyy-MM-dd',\n\tdefault_datetime_format: 'yyyy-MM-dd h:mm a',\n",
         "\tdefault_currency: 'EUR',\n\tdefault_date_format: 'dd.MM.yyyy',\n\tdefault_datetime_format: 'dd.MM.yyyy HH:mm',\n"),
    ],
    'routes/setup/+page.server.ts': [
        ("import { normalizeEmail } from '$lib/server/users';\n",
         "import { normalizeEmail } from '$lib/server/users';\nimport { enableMapsAfterSetup } from '$lib/server/mapsAutoEnableDe';\n"),
        ("\t\tcookies.set('session', createSession(user.id, ip, userAgent), sessionCookieOptions());\n\t\tthrow redirect(303, '/');",
         "\t\tcookies.set('session', createSession(user.id, ip, userAgent), sessionCookieOptions());\n"
         "\t\tenableMapsAfterSetup(user.id);\n"
         "\t\tthrow redirect(303, '/');"),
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
open('lib/server/mapsAutoEnableDe.ts', 'w', encoding='utf-8').write(HELPER)
sys.exit(1 if bad else 0)
