"""Shablonlar va Python koddan tarjima qilinadigan matnlarni (msgid) yig'adi.

xgettext talab qilmaydi. Natija: locale/<til>/LC_MESSAGES/django.po yangilanadi —
mavjud tarjimalar saqlanadi, yangi matnlar bo'sh msgstr bilan qo'shiladi.

Ishlatish:  python scripts/i18n_extract.py
"""
import ast
import pathlib
import re

BASE = pathlib.Path(__file__).resolve().parent.parent
LANGS = ['ru', 'en']

TPL_PATTERNS = [
    re.compile(r'\{%\s*translate\s+"((?:[^"\\]|\\.)*)"'),
    re.compile(r"\{%\s*translate\s+'((?:[^'\\]|\\.)*)'"),
    re.compile(r'_\("((?:[^"\\]|\\.)*)"\)'),
    re.compile(r"_\('((?:[^'\\]|\\.)*)'\)"),
]


def from_templates():
    ids = set()
    for p in (BASE / 'templates').rglob('*.html'):
        src = p.read_text(encoding='utf-8')
        for pat in TPL_PATTERNS:
            ids.update(pat.findall(src))
    return ids


def from_python():
    ids = set()
    for p in (BASE / 'apps').rglob('*.py'):
        if 'migrations' in p.parts:
            continue
        tree = ast.parse(p.read_text(encoding='utf-8-sig'))
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == '_'
                    and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
                ids.add(node.args[0].value)
    return ids


def po_escape(s):
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')


def read_po(path):
    """Oddiy .po o'quvchi: {msgid: msgstr}."""
    entries = {}
    if not path.exists():
        return entries
    msgid = msgstr = None
    cur = None

    def unq(s):
        return bytes(s[1:-1], 'utf-8').decode('unicode_escape').encode('latin-1').decode('utf-8')

    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith('msgid '):
            if msgid is not None:
                entries[msgid] = msgstr
            msgid, msgstr, cur = unq(line[6:]), '', 'id'
        elif line.startswith('msgstr '):
            msgstr, cur = unq(line[7:]), 'str'
        elif line.startswith('"') and cur:
            if cur == 'id':
                msgid += unq(line)
            else:
                msgstr += unq(line)
    if msgid is not None:
        entries[msgid] = msgstr
    entries.pop('', None)
    return entries


def write_po(path, lang, ids, old):
    path.parent.mkdir(parents=True, exist_ok=True)
    out = [
        'msgid ""',
        'msgstr ""',
        '"Content-Type: text/plain; charset=UTF-8\\n"',
        f'"Language: {lang}\\n"',
        '',
    ]
    for mid in sorted(ids, key=str.lower):
        out += [f'msgid "{po_escape(mid)}"', f'msgstr "{po_escape(old.get(mid, ""))}"', '']
    path.write_text('\n'.join(out), encoding='utf-8', newline='\n')


def main():
    ids = {i.encode('utf-8').decode('unicode_escape').encode('latin-1').decode('utf-8') if '\\' in i else i
           for i in from_templates()} | from_python()
    ids.discard('')
    for lang in LANGS:
        path = BASE / 'locale' / lang / 'LC_MESSAGES' / 'django.po'
        old = read_po(path)
        write_po(path, lang, ids, old)
        missing = [i for i in ids if not old.get(i)]
        print(f'{lang}: {len(ids)} ta matn, tarjimasiz: {len(missing)}')


if __name__ == '__main__':
    main()
