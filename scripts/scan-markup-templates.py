"""List English-looking template literals inside Svelte MARKUP expressions ({`...`} and attr={`...`}).
Usage: scan_markup_tpl.py <src> -> prints 'file<TAB>literal' lines (sorted, unique)."""
import os, re, sys
src = sys.argv[1]
EN = re.compile(r"\b(the|this|your|you|delete|remove|detach|cannot|undone|from|with|for|of|and|no|add|edit|open|view|show|hide|save|select|copy|move)\b", re.I)
out = set()
for root, _, files in os.walk(src):
    for f in files:
        if not f.endswith('.svelte'):
            continue
        p = os.path.join(root, f)
        t = open(p, encoding='utf-8').read()
        t = re.sub(r'<script[^>]*>.*?</script>', '', t, flags=re.S)
        t = re.sub(r'<style[^>]*>.*?</style>', '', t, flags=re.S)
        for m in re.finditer(r'`((?:[^`\\]|\\.)*)`', t):
            s = m.group(1)
            plain = re.sub(r'\$\{[^}]*\}', '', s)
            if re.search(r'[äöüÄÖÜß]', plain) or not re.search(r'[A-Za-z]{3,} [A-Za-z]{2,}', plain):
                continue
            if EN.search(plain) and not re.fullmatch(r'[\s\w-]*', plain.replace(' ', '')) or (EN.search(plain) and ' ' in plain.strip()):
                if re.fullmatch(r'[a-z0-9 _:/.\-\[\]()=!&|?]*', plain.strip()):
                    continue  # class lists, urls
                out.add(f'{os.path.relpath(p, src)}\t{s}')
for l in sorted(out):
    print(l)
