"""scripts/i18n_translations.py dagi tarjimalarni locale/{ru,en}/LC_MESSAGES/django.po ga yozadi."""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from i18n_extract import po_escape, read_po  # noqa: E402
from i18n_translations import TR  # noqa: E402

BASE = pathlib.Path(__file__).resolve().parent.parent
PH = re.compile(r'%\([a-z_0-9]+\)s')


def main():
    bad = [k for k, (ru, en) in TR.items() if sorted(PH.findall(k)) != sorted(PH.findall(ru)) or sorted(PH.findall(k)) != sorted(PH.findall(en))]
    if bad:
        sys.exit(f'Placeholder mos emas: {bad}')
    for idx, lang in enumerate(['ru', 'en']):
        path = BASE / 'locale' / lang / 'LC_MESSAGES' / 'django.po'
        entries = read_po(path)
        missing = []
        for mid in entries:
            if mid in TR:
                entries[mid] = TR[mid][idx]
            elif not entries[mid]:
                missing.append(mid)
        lines = ['msgid ""', 'msgstr ""', '"Content-Type: text/plain; charset=UTF-8\\n"', f'"Language: {lang}\\n"', '']
        for mid in sorted(entries, key=str.lower):
            lines += [f'msgid "{po_escape(mid)}"', f'msgstr "{po_escape(entries[mid])}"', '']
        path.write_text('\n'.join(lines), encoding='utf-8', newline='\n')
        print(f'{lang}: {len(entries)} ta, tarjimasiz: {len(missing)} {missing[:10]}')


if __name__ == '__main__':
    main()
