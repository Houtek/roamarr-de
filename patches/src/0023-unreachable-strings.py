"""Build patch 0023: English UI text that no translation table can reach.

- job history: `parts.push('Auto-backup paused (backoff)')`, a plain call argument (de.expr.json
  covers branches, fallbacks and a few named calls, not `push`).
- backup list: the ConfirmButton `message` attribute mixes text with `{backup.name}`; the markup
  table only matches attributes without expressions. confirmLabel / button text stay for de.json.
- reminders list: the delete confirm nests a template in a template
  (`Delete ${row.name ? `"${row.name}"` : 'this reminder'}? …`). Upstream PR visorcraft/Roamarr#34
  moves it to the message catalog; retire this hunk once that is released.

All three are display-only: shown in the page or a confirm dialog, never compared or stored.
Run inside src/ with 0001-0022 applied.
"""
edits = {
    'routes/job-history/+page.svelte': [
        ("parts.push('Auto-backup paused (backoff)');",
         "parts.push('Auto-Backup pausiert (Backoff)');"),
    ],
    'routes/backup/+page.svelte': [
        ('message="Delete {backup.name}? This removes the stored archive permanently."',
         'message="{backup.name} löschen? Das gespeicherte Archiv wird endgültig entfernt."'),
    ],
    'routes/profile/reminders/+page.svelte': [
        ("`Delete ${row.name ? `\"${row.name}\"` : 'this reminder'}? This cannot be undone.`",
         "`${row.name ? `„${row.name}“` : 'Diese Erinnerung'} löschen? Das kann nicht rückgängig gemacht werden.`"),
    ],
}
n = 0
for path, reps in edits.items():
    t = open(path, encoding='utf-8').read()
    for a, b in reps:
        assert t.count(a) == 1, (path, a, t.count(a))
        t = t.replace(a, b)
        n += 1
    open(path, 'w', encoding='utf-8').write(t)
print(f'unreachable strings: {n} translated')
