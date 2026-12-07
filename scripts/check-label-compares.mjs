// Fail the build when upstream code COMPARES a string literal that a script table translates.
// Run on the patched tree, before the tables are applied.
//
// Why: de.script.json / de.expr.json rewrite literals in one file, and the code may compare the same text in
// another file. Example (2026-12-07): lib/segmentDetailsDisplay.ts label 'Notes' became 'Notizen', the trip
// page tested `row.label === 'Notes'`, so segment notes never rendered Markdown in the German build for months.
// Checked forms: `=== 'X'`, `!== 'X'`, `'X' ===`, `case 'X':`, `.includes('X')`, `.startsWith('X')`, `.endsWith('X')`.
// A hit is either a real bug (fix it with a patch) or a different meaning of the same word: then list it in
// ALLOWED below as "<file>::<literal>" with the reason.
//
// Usage: node scripts/check-label-compares.mjs <upstream>/src <kit-dir>
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';

const [src, kit] = process.argv.slice(2);
const ALLOWED = new Map([
	['lib/combobox.ts::End', 'keyboard key name (event.key), not the "End" label translated on other pages'],
	// "*::X" = every file: X is compared as a data value everywhere, the table only rewrites displayed text
	['*::segment', "refType value; reminders/[id]/edit's expr entry only rewrites the displayed conditional text"],
]);

const translated = new Map(); // literal -> set of files whose table entry rewrites it
for (const t of ['de.script.json', 'de.expr.json']) {
	const table = JSON.parse(readFileSync(join(kit, t), 'utf8'));
	for (const [file, entries] of Object.entries(table)) {
		for (const literal of Object.keys(entries)) {
			if (!translated.has(literal)) translated.set(literal, new Set());
			translated.get(literal).add(file);
		}
	}
}

const re = /(?:[!=]==\s*'([^'\n]{1,120})'|'([^'\n]{1,120})'\s*[!=]==|case\s+'([^'\n]{1,120})'\s*:|\.(?:includes|startsWith|endsWith)\(\s*'([^'\n]{1,120})'\s*\))/g;
function* walk(dir) {
	for (const name of readdirSync(dir)) {
		const p = join(dir, name);
		if (statSync(p).isDirectory()) yield* walk(p);
		else if (/\.(ts|svelte)$/.test(name) && !/\.(test|spec)\.ts$/.test(name)) yield p;
	}
}

const hits = [];
for (const p of walk(src)) {
	const rel = relative(src, p);
	readFileSync(p, 'utf8').split('\n').forEach((line, i) => {
		for (const m of line.matchAll(re)) {
			const literal = m[1] ?? m[2] ?? m[3] ?? m[4];
			if (!translated.has(literal) || ALLOWED.has(`${rel}::${literal}`) || ALLOWED.has(`*::${literal}`)) continue;
			hits.push(`${rel}:${i + 1}: compares '${literal}', which the tables translate in ${[...translated.get(literal)].join(', ')}`);
		}
	});
}
if (hits.length) {
	console.error('label compares: code compares text that the kit translates (see scripts/check-label-compares.mjs):');
	for (const h of hits) console.error('  ' + h);
	process.exit(1);
}
console.log('label compares: none against translated literals');
