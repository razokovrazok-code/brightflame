"""static/css/themes.css ni yaratadi: 'light' va 'dark' mavzulari uchun override'lar.

Shablonlar Tailwind utility klasslaridan (bg-white, text-gray-700, bg-green-100 ...) foydalanadi,
shuning uchun dark mavzuda ularni yuqoriroq specificity bilan qayta belgilaymiz.
Ishlatish: python scripts/build_themes_css.py
"""
import pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / 'static' / 'css' / 'themes.css'

# Tailwind 500-rang (RGB) — dark mavzuda pastel fonlar shu rangning shaffof varianti bo'ladi
COLORS = {
    'green': (34, 197, 94), 'emerald': (16, 185, 129), 'red': (239, 68, 68), 'orange': (249, 115, 22),
    'yellow': (234, 179, 8), 'amber': (245, 158, 11), 'blue': (59, 130, 246), 'sky': (14, 165, 233),
    'indigo': (99, 102, 241), 'violet': (139, 92, 246), 'purple': (168, 85, 247), 'teal': (20, 184, 166),
}
# Dark mavzuda matn uchun ochroq (Tailwind 300) ranglar
LIGHT_TEXT = {
    'green': '#86efac', 'emerald': '#6ee7b7', 'red': '#fca5a5', 'orange': '#fdba74', 'yellow': '#fde047',
    'amber': '#fcd34d', 'blue': '#93c5fd', 'sky': '#7dd3fc', 'indigo': '#a5b4fc', 'violet': '#c4b5fd',
    'purple': '#d8b4fe', 'teal': '#5eead4',
}

D = 'html[data-theme="dark"]'
L = 'html[data-theme="light"]'

css = ['/* Avtomatik yaratilgan: scripts/build_themes_css.py — qo\'lda tahrirlamang */', '']

# ── Light: oq sidebar, neytral fon ───────────────────────────────────────────
css.append(f'''{L} {{ --brand-soft: #f1f3fb; --brand-line: #e5e7ef; }}
{L} body {{ background: #f5f6fa; }}
{L} .sidebar {{ background: #ffffff; box-shadow: 0 10px 40px -20px rgba(30, 40, 90, .35); border: 1px solid #eceef5; }}
{L} .sidebar-orb {{ display: none; }}
{L} .sidebar h1, {L} .sidebar .text-white {{ color: #1f2340 !important; }}
{L} .sidebar .text-white\\/65, {L} .sidebar .text-white\\/70 {{ color: #8a90a8 !important; }}
{L} .sidebar .bg-white\\/20, {L} .sidebar .bg-white\\/15 {{ background: var(--brand-soft) !important; }}
{L} .sidebar-link {{ color: #4b5170; }}
{L} .sidebar-link:hover {{ background: var(--brand-soft); color: var(--brand-ink); }}
{L} .sidebar-link.active {{ background: linear-gradient(90deg, var(--brand-1), var(--brand-2)); color: #fff; }}
{L} .sidebar-section {{ color: #a0a6bd; }}
{L} .sidebar .sb-avatar {{ background: linear-gradient(135deg, var(--brand-1), var(--brand-2)); color: #fff !important; }}
{L} .sidebar .sb-logout {{ background: var(--brand-soft); color: var(--brand-ink); }}
{L} .sidebar .sb-logo-icon {{ color: var(--brand-1) !important; }}
''')

# ── Dark ─────────────────────────────────────────────────────────────────────
css.append(f'''{D} {{ color-scheme: dark; --brand-1: #6d83ff; --brand-2: #8b5cf6; --brand-3: #312e81; --brand-ink: #a5b4ff;
  --brand-soft: rgba(109, 131, 255, .14); --brand-line: #2a3050; }}
{D} body {{ background: radial-gradient(1000px 500px at 100% -10%, #1c2250 0%, transparent 60%), #0c0f1d; color: #d6dbf5; }}
{D} .sidebar {{ background: linear-gradient(170deg, #1b2150 0%, #191a3d 50%, #11132a 100%); box-shadow: 0 24px 50px -18px rgba(0, 0, 0, .8); border: 1px solid #262b4d; }}
{D} .sidebar-link.active {{ background: linear-gradient(90deg, var(--brand-1), var(--brand-2)); color: #fff; }}
{D} .card, {D} .bg-white, {D} .btn-secondary, {D} .cat-tab, {D} .page-btn {{ background-color: #151a30 !important; border-color: #242a48 !important; }}
{D} .card {{ box-shadow: 0 12px 40px -22px rgba(0, 0, 0, .9); }}
{D} .cat-tab.active {{ background: linear-gradient(90deg, var(--brand-1), var(--brand-2)) !important; }}
{D} .form-input, {D} .form-select, {D} .form-fields input:not([type=checkbox]):not([type=radio]), {D} .form-fields select, {D} .form-fields textarea,
{D} input[type=text], {D} input[type=number], {D} input[type=date], {D} input[type=password], {D} input[type=email], {D} select, {D} textarea {{
  background-color: #0f1326 !important; color: #e2e6ff !important; border-color: #2a3050 !important; }}
{D} .bg-gray-50, {D} .bg-gray-100 {{ background-color: #1b2140 !important; }}
{D} .bg-gray-200 {{ background-color: #262c4d !important; }}
{D} .border-gray-100, {D} .border-gray-200, {D} .border-gray-300, {D} .border-b, {D} .border-t {{ border-color: #252b4a !important; }}
{D} .border-gray-800 {{ border-color: #c7cdf0 !important; }}
{D} .text-gray-900, {D} .text-gray-800 {{ color: #eef0ff !important; }}
{D} .text-gray-700, {D} .text-gray-600 {{ color: #c3c9e8 !important; }}
{D} .text-gray-500, {D} .text-gray-400 {{ color: #8f97bd !important; }}
{D} .text-gray-300 {{ color: #5d6590 !important; }}
{D} .table-cell {{ color: #c3c9e8; }}
{D} .card, {D} main label {{ color: #d6dbf5; }}
{D} main tbody tr[class*="bg-red-50"] {{ background-color: rgba(239, 68, 68, .09) !important; }}
{D} main tbody tr {{ border-bottom-color: #1f2542; }}
{D} main tbody tr:hover {{ background: #1a2040; }}
{D} .table-thead {{ background: #1c2348; }}
{D} .page-title {{ background: linear-gradient(90deg, #8ea0ff, #b794ff); -webkit-background-clip: text; background-clip: text; }}
{D} main::-webkit-scrollbar-thumb, {D} .overflow-x-auto::-webkit-scrollbar-thumb {{ background: #2f3766; }}
{D} .ui-switch {{ background: #151a30; border-color: #242a48; }}
''')
for name, (r, g, b) in COLORS.items():
    css.append(f'{D} .bg-{name}-50 {{ background-color: rgba({r}, {g}, {b}, .10) !important; }}')
    css.append(f'{D} .bg-{name}-100 {{ background-color: rgba({r}, {g}, {b}, .18) !important; }}')
    css.append(f'{D} .border-{name}-200 {{ border-color: rgba({r}, {g}, {b}, .35) !important; }}')
    for shade in (500, 600, 700, 800):
        css.append(f'{D} .text-{name}-{shade} {{ color: {LIGHT_TEXT[name]} !important; }}')

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text('\n'.join(css) + '\n', encoding='utf-8', newline='\n')
print('written', OUT, len(css), 'lines')
