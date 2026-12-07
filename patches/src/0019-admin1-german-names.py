"""Build patch 0019: German names for German, Austrian and Swiss states/cantons; German state field label
(release 2, 2026-12-07).

Run inside src/ with 0001-0018 applied. Every anchor must occur exactly once, or this exits non-zero.

The state/province select (`lib/components/Admin1Select.svelte`) lists GeoNames `admin1CodesASCII.txt` names,
which are English: Bavaria, Hesse, Lower Saxony, North Rhine-Westphalia, "State of Berlin", Vienna, Tyrol,
Zurich, Geneva ... (found on roamarr-test 2026-12-07, new-trip form). Its label default was English and the
empty option read "Auswählen state / province / territory" (word order of the English template).

1. New `lib/admin1De.ts`: display-only German names keyed by country + GeoNames admin1 code (DE 16, AT 9,
   CH 26). Stored data keeps the codes; nothing in the DB changes. Other countries keep GeoNames' names
   (US state names stay English: user decision 2026-09).
2. `travelDataRepo.ts` `listAdmin1LabelsForCountry` and `listAdmin1ForCountry` (the only two readers, behind
   `/api/admin1` and the city search's state hint) return the German name and sort with German collation.
3. Admin1Select: label "Bundesland / Region", empty option "Bitte auswählen".
"""
import sys

HELPER = '''/**
 * Kit (roamarr-de): German display names for GeoNames admin1 regions of DE, AT and CH.
 * GeoNames' admin1CodesASCII.txt has English names (Bavaria, Vienna, Zurich). Keyed by country + admin1 code
 * as stored; display only, the stored codes are unchanged. Other countries keep the GeoNames name.
 */
const ADMIN1_DE: Record<string, Record<string, string>> = {
	DE: {
		'01': 'Baden-Württemberg', '02': 'Bayern', '03': 'Bremen', '04': 'Hamburg', '05': 'Hessen',
		'06': 'Niedersachsen', '07': 'Nordrhein-Westfalen', '08': 'Rheinland-Pfalz', '09': 'Saarland',
		'10': 'Schleswig-Holstein', '11': 'Brandenburg', '12': 'Mecklenburg-Vorpommern', '13': 'Sachsen',
		'14': 'Sachsen-Anhalt', '15': 'Thüringen', '16': 'Berlin'
	},
	AT: {
		'01': 'Burgenland', '02': 'Kärnten', '03': 'Niederösterreich', '04': 'Oberösterreich', '05': 'Salzburg',
		'06': 'Steiermark', '07': 'Tirol', '08': 'Vorarlberg', '09': 'Wien'
	},
	CH: {
		AG: 'Aargau', AI: 'Appenzell Innerrhoden', AR: 'Appenzell Ausserrhoden', BE: 'Bern', BL: 'Basel-Landschaft',
		BS: 'Basel-Stadt', FR: 'Freiburg', GE: 'Genf', GL: 'Glarus', GR: 'Graubünden', JU: 'Jura', LU: 'Luzern',
		NE: 'Neuenburg', NW: 'Nidwalden', OW: 'Obwalden', SG: 'St. Gallen', SH: 'Schaffhausen', SO: 'Solothurn',
		SZ: 'Schwyz', TG: 'Thurgau', TI: 'Tessin', UR: 'Uri', VD: 'Waadt', VS: 'Wallis', ZG: 'Zug', ZH: 'Zürich'
	}
};

export function admin1NameDe(countryCode: string, admin1Code: string, fallback: string): string {
	return ADMIN1_DE[countryCode.toUpperCase()]?.[admin1Code] ?? fallback;
}
'''

edits = {
    'lib/server/repositories/travelDataRepo.ts': [
        ("\treturn new Map(rows.map((r) => [r.admin1_code, r.name]));\n",
         "\treturn new Map(rows.map((r) => [r.admin1_code, admin1NameDe(r.country_code, r.admin1_code, r.name)]));\n"),
        ("\t\t\tadmin1Code: r.admin1_code,\n\t\t\tname: r.name,\n\t\t\tasciiName: r.ascii_name\n",
         "\t\t\tadmin1Code: r.admin1_code,\n\t\t\tname: admin1NameDe(r.country_code, r.admin1_code, r.name),\n\t\t\tasciiName: r.ascii_name\n"),
        ("\t\treturn labeled.sort((a, b) => a.name.localeCompare(b.name));\n",
         "\t\treturn labeled.sort((a, b) => a.name.localeCompare(b.name, 'de'));\n"),
    ],
    'lib/components/Admin1Select.svelte': [
        ("\t\tlabel = 'State / province / territory',\n", "\t\tlabel = 'Bundesland / Region',\n"),
        ("\t\t\t<option value=\"\">Select {label.toLowerCase()}</option>\n",
         "\t\t\t<option value=\"\">Bitte auswählen</option>\n"),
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
    if path.endswith('travelDataRepo.ts'):
        first_import = t.index('import ')
        t = t[:first_import] + "import { admin1NameDe } from '$lib/admin1De';\n" + t[first_import:]
    open(path, 'w', encoding='utf-8').write(t)
open('lib/admin1De.ts', 'w', encoding='utf-8').write(HELPER)
sys.exit(1 if bad else 0)
