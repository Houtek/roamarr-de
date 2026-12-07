"""Build patch 0017: German fresh-install defaults, maps on after setup (release 2, 2026-12-07).

Run inside src/ with 0001-0016 applied. Every anchor must occur exactly once, or this exits non-zero.
Only a NEW instance is affected: the settings row is created once from HARDCODED_DEFAULTS (existing rows,
e.g. prod, keep their values). The DB schema's staticDefault()s stay: they only fill columns that a
migration adds, and changing them would touch the migrations.

1. Defaults: set by the setup action (see 1b below; the initial migration seeds the row, so HARDCODED_DEFAULTS
   alone never reached a fresh install) and, for the repair fallback, in settingsRepo.ts HARDCODED_DEFAULTS: currency EUR (the setup admin inherits it),
   date format dd.MM.yyyy, date-time format dd.MM.yyyy HH:mm (both are options of patch 0009 / upstream's
   DATE_FORMAT_OPTIONS). maps_enabled stays false here on purpose, see 2.
2. Maps on (user decision 2026-12-07). Upstream's "Enable maps" button first downloads the GeoNames cities and
   the globe texture, then sets the flag; the flag alone gives an empty city search and no globe. So the setup
   action starts the same steps in the background after the admin account exists (the setup page does not
   wait for the download). The admin is told either way by an in-app notification (plus e-mail/webhook if
   configured): success; cities ok but globe texture failed (maps stay on, the texture is optional; the message names
   the retry button); or cities failed (maps stay off). The reason includes the network cause, not only "fetch failed".
   User requirement 2026-12-07: no silent failure. Skipped under vitest (no downloads in the test suite).
3. Globe texture URL: NASA's old image host is gone; same file from assets.science.nasa.gov (see the edit).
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
/** Error text with its network cause: undici only says "fetch failed" and puts the reason in `cause`. */
function describeError(e: unknown): string {
	if (!(e instanceof Error)) return String(e).slice(0, 200);
	const cause = (e as { cause?: unknown }).cause;
	const extra = cause instanceof Error ? ` (${cause.message})` : '';
	return `${e.message}${extra}`.slice(0, 200);
}

export function enableMapsAfterSetup(adminId: number): void {
	if (process.env.VITEST) return;
	void (async () => {
		const notify = async (title: string, body: string) => {
			try {
				await deliver(adminId, { title, body, link: '/general/maps', linkLabel: 'Karteneinstellungen' });
			} catch (e2) {
				console.error('[roamarr-de] could not notify the admin about the maps setup', e2);
			}
		};
		// Step 1: city database. Upstream's import switches maps on by itself when it succeeds.
		let imported = 0;
		try {
			if (getMapSettings().cityCount === 0) ({ imported } = await importCitiesFromUrl());
			updateSettings({ mapsEnabled: true });
		} catch (e) {
			console.error('[roamarr-de] enabling maps after setup failed (city database)', e);
			await notify(
				'Karten konnten nicht eingerichtet werden',
				`Der Download der Städtedatenbank nach der Einrichtung ist fehlgeschlagen: ${describeError(e)}. Die Karten bleiben ausgeschaltet. Unter Konfiguration > Karten kannst du sie mit „Karten aktivieren“ erneut einrichten.`
			);
			return;
		}
		// Step 2: globe texture. Optional: the 2D map and city search work without it.
		let textureError: string | null = null;
		if (!hasMapTexture()) {
			try {
				await importMapTexture();
			} catch (e) {
				console.error('[roamarr-de] maps after setup: globe texture download failed', e);
				textureError = describeError(e);
			}
		}
		logAudit(adminId, 'maps_enable', 'settings', 1, { citiesImported: imported, textureReady: hasMapTexture(), auto: 'setup' });
		const cities = `${imported.toLocaleString('de-DE')} Städte importiert`;
		if (textureError) {
			await notify(
				'Karten sind eingerichtet, Erdtextur fehlt',
				`Die Karten wurden nach der Einrichtung aktiviert (${cities}). Die Erdtextur für den 3D-Globus konnte nicht heruntergeladen werden: ${textureError}. Unter Konfiguration > Karten kannst du sie mit „Texturen erneut importieren“ nachladen.`
			);
		} else {
			await notify('Karten sind eingerichtet', `Die Karten wurden nach der Einrichtung automatisch aktiviert (${cities}).`);
		}
	})();
}
'''

edits = {
    'lib/server/repositories/settingsRepo.ts': [
        ("\tdefault_currency: 'USD',\n\tdefault_date_format: 'yyyy-MM-dd',\n\tdefault_datetime_format: 'yyyy-MM-dd h:mm a',\n",
         "\tdefault_currency: 'EUR',\n\tdefault_date_format: 'dd.MM.yyyy',\n\tdefault_datetime_format: 'dd.MM.yyyy HH:mm',\n"),
    ],
    'lib/server/mapsAssets.ts': [
        # 3. NASA moved Earth Observatory's image archive: eoimages.gsfc.nasa.gov times out (A and AAAA, from
        #    dockerhost, container and workstation, since at least 2026-11-16), visibleearth.nasa.gov record 73909
        #    redirects to science.nasa.gov, which serves the SAME file (same name, 5400x2700, 2,566,770 bytes) from
        #    assets.science.nasa.gov. Verified 2026-12-07 from the roamarr-test container: HTTP 200, JPEG magic ok.
        ("\t'https://eoimages.gsfc.nasa.gov/images/imagerecords/73000/73909/world.topo.bathy.200412.3x5400x2700.jpg';\n",
         "\t'https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/bmng-topography-bathymetry/december/world.topo.bathy.200412.3x5400x2700.jpg';\n"),
    ],
    'routes/setup/+page.server.ts': [
        # 1b. The initial DB migration (mongrelMigrations/0001_initial.ts) creates the settings row on the very
        #     first start with the schema's upstream defaults, so HARDCODED_DEFAULTS never reach a fresh install
        #     (found on roamarr-test 2026-12-07: USD + ISO formats after setup). Setup runs only on a new
        #     instance, so set the German defaults there, after the "already set up" guard.
        ("\tif (s.setupComplete || usersRepo.countUsers() > 0) throw new Error('already set up');\n",
         "\tif (s.setupComplete || usersRepo.countUsers() > 0) throw new Error('already set up');\n"
         "\t// kit: German defaults for a new instance (the initial migration seeded upstream's USD / ISO formats)\n"
         "\tupdateSettings({ defaultCurrency: 'EUR', defaultDateFormat: 'dd.MM.yyyy', defaultDatetimeFormat: 'dd.MM.yyyy HH:mm' });\n"),
        ("\t\tdefault_currency: s.defaultCurrency,\n", "\t\tdefault_currency: getSettings().defaultCurrency,\n"),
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
