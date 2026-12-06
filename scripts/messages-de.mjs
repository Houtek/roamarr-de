// roamarr-de: German for upstream's Paraglide messages (messages/en.json), applied at build time.
//
// - Writes <upstream>/messages/de.json from the kit's messages.de.json. A key upstream added that the kit
//   has no German for is filled with the English text (so the build never ships an empty message) and
//   listed; keys the kit has but upstream dropped are listed as stale. Placeholders ({name}) must match.
// - Makes German the base locale and the only strategy, so every visitor gets German, whatever the
//   browser language. That matches the rest of the kit, which rewrites the remaining hardcoded English
//   in place. English stays available as a second locale (nothing selects it).
//
// Usage: node scripts/messages-de.mjs <upstream-dir>
//   I18N_REPORT=<file> also appends the missing keys (as 'message:<key>') to apply.mjs's report array.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const kit = join(dirname(fileURLToPath(import.meta.url)), '..');
const up = process.argv[2];
if (!up) throw new Error('usage: messages-de.mjs <upstream-dir>');

const fail = (msg) => {
	console.error(`messages-de: ${msg}`);
	process.exit(1);
};
const placeholders = (s) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort().join(',');

const en = JSON.parse(readFileSync(join(up, 'messages/en.json'), 'utf8'));
const de = JSON.parse(readFileSync(join(kit, 'messages.de.json'), 'utf8'));

const out = {};
const missing = [];
for (const [key, value] of Object.entries(en)) {
	if (key === '$schema') {
		out[key] = value;
		continue;
	}
	if (typeof de[key] === 'string') {
		if (placeholders(de[key]) !== placeholders(value)) fail(`placeholders differ for ${key}: "${value}" vs "${de[key]}"`);
		out[key] = de[key];
	} else {
		out[key] = value;
		missing.push(key);
	}
}
const stale = Object.keys(de).filter((key) => key !== '$schema' && !(key in en));
writeFileSync(join(up, 'messages/de.json'), JSON.stringify(out, null, '\t') + '\n');

// project.inlang/settings.json: en-only upstream -> German base locale, English kept as second locale
const settingsPath = join(up, 'project.inlang/settings.json');
const settings = JSON.parse(readFileSync(settingsPath, 'utf8'));
if (settings.baseLocale !== 'en' || JSON.stringify(settings.locales) !== '["en"]')
	fail(`unexpected inlang settings (baseLocale ${settings.baseLocale}, locales ${JSON.stringify(settings.locales)}); review this step`);
settings.baseLocale = 'de';
settings.locales = ['de', 'en'];
writeFileSync(settingsPath, JSON.stringify(settings, null, '\t') + '\n');

// paraglide.config.js: browser language -> always the base locale (German)
const configPath = join(up, 'project.inlang/paraglide.config.js');
const config = readFileSync(configPath, 'utf8');
const strategy = "strategy: ['preferredLanguage', 'baseLocale']";
if (config.split(strategy).length !== 2) fail(`expected exactly one "${strategy}" in ${configPath}`);
writeFileSync(configPath, config.replace(strategy, "strategy: ['baseLocale'] // roamarr-de: always German"));

if (process.env.I18N_REPORT) {
	// apply.mjs writes the report as a sorted array of untranslated strings; add ours as 'message:<key>'
	const file = process.env.I18N_REPORT;
	const report = existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) : [];
	writeFileSync(file, JSON.stringify([...report, ...missing.map((key) => `message:${key}`)], null, 1));
}
console.log(`messages: ${Object.keys(out).length - 1} keys, ${missing.length} without German (English kept)${missing.length ? ': ' + missing.join(', ') : ''}`);
if (stale.length) console.log(`messages: ${stale.length} stale kit keys (not in upstream): ${stale.join(', ')}`);
