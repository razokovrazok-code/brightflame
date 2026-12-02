"""locale/*/LC_MESSAGES/django.po -> django.mo (GNU gettext / msgfmt talab qilinmaydi).

Dockerfile'da build paytida ishga tushiriladi; .mo fayllar git'ga qo'shilmaydi.
"""
import ast
import pathlib
import struct

from django.conf import settings
from django.core.management.base import BaseCommand


def parse_po(text):
    entries, msgid, msgstr, cur = {}, None, None, None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith('msgid '):
            if msgid is not None:
                entries[msgid] = msgstr
            msgid, msgstr, cur = ast.literal_eval(line[6:]), '', 'id'
        elif line.startswith('msgstr '):
            msgstr, cur = ast.literal_eval(line[7:]), 'str'
        elif line.startswith('"') and cur:
            if cur == 'id':
                msgid += ast.literal_eval(line)
            else:
                msgstr += ast.literal_eval(line)
    if msgid is not None:
        entries[msgid] = msgstr
    # Sarlavha ('') saqlanadi; tarjimasiz yozuvlar tashlab ketiladi (manba matn ko'rsatiladi)
    return {k: v for k, v in entries.items() if v or k == ''}


def write_mo(entries, path):
    """CPython Tools/i18n/msgfmt.py bilan bir xil format."""
    keys = sorted(entries)
    ids = strs = b''
    offsets = []
    for k in keys:
        kb, vb = k.encode('utf-8'), entries[k].encode('utf-8')
        offsets.append((len(ids), len(kb), len(strs), len(vb)))
        ids += kb + b'\0'
        strs += vb + b'\0'
    keystart = 7 * 4 + 16 * len(keys)
    valuestart = keystart + len(ids)
    koffsets, voffsets = [], []
    for o1, l1, o2, l2 in offsets:
        koffsets += [l1, o1 + keystart]
        voffsets += [l2, o2 + valuestart]
    header = struct.pack('<Iiiiiii', 0x950412de, 0, len(keys), 7 * 4, 7 * 4 + len(keys) * 8, 0, 0)
    path.write_bytes(header + struct.pack(f'<{len(koffsets) + len(voffsets)}i', *koffsets, *voffsets) + ids + strs)


class Command(BaseCommand):
    help = "locale/ ichidagi .po fayllarni .mo ga kompilyatsiya qiladi (msgfmt kerak emas)."

    def handle(self, *args, **options):
        for base in settings.LOCALE_PATHS:
            for po in sorted(pathlib.Path(base).glob('*/LC_MESSAGES/*.po')):
                entries = parse_po(po.read_text(encoding='utf-8'))
                entries.setdefault('', 'Content-Type: text/plain; charset=UTF-8\n')
                write_mo(entries, po.with_suffix('.mo'))
                self.stdout.write(f'{po.parent.parent.name}: {len(entries) - 1} ta tarjima -> {po.with_suffix(".mo").name}')
