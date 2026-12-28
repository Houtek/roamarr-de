"""Build patch 0023: English UI text that no translation table can reach.

- job history: `parts.push('Auto-backup paused (backoff)')`, a plain call argument (de.expr.json
  covers branches, fallbacks and a few named calls, not `push`).
- backup list: the ConfirmButton `message` attribute mixes text with `{backup.name}`; the markup
  table only matches attributes without expressions. confirmLabel / button text stay for de.json.
- (retired with v0.62.2) the reminders delete confirm: upstream PR visorcraft/Roamarr#34 moved it to
  the message catalog; its German is in messages.de.json.

Both are display-only: shown in the page or a confirm dialog, never compared or stored.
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
