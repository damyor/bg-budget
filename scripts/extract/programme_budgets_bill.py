#!/usr/bin/env python3
"""Extracts the spending units' programme budgets that came with the 2027 State Budget bill
(„Проектобюджет за 2027 г. и актуализирана бюджетна прогноза за периода 2028–2029 г. в програмен
формат“, one PDF per unit) into the two CSVs programme_budgets.py makes from the government's
decrees, in the same format:

  <prefix>-programmes.csv       units, policy / functional areas and programmes
  <prefix>-programme-lines.csv  staff, running costs, capital and the named administered items

Only what each unit spends from its own budget („По бюджета на ПРБ“) is taken, not its EU accounts.

  python3 -P scripts/extract/programme_budgets_bill.py data/cache/bill-2027/x \
      data/sources/budget-2027/state-budget-2027

The PDFs have no common layout, so words are placed by their position on the page: into the six
year columns by the nearest column centre, and into table rows by the ruled lines around them.
Nothing is taken on trust:

- lines add up to the programme's departmental (I.1), administered (II.) and budget totals;
- each programme equals its row in the unit's summary table for 2027;
- programmes add up to the area and the areas to the unit, and each equals the adopted act
  (<prefix>-spending-units.csv).

The script stops on any other difference than those listed in ADJUSTMENTS (rounding, misprints)
and VOTED (what Parliament changed), both explained in the source README. Names are taken from the
2026 (then 2025) decree when the code is the same and the wording differs only in spelling, and
from an earlier run of this script; new names are left blank for writing in by hand.

Needs pdfplumber.
"""

import csv
import difflib
import itertools
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import pdfplumber
from pdfplumber.utils import extract_words

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from programme_budgets import LINE_COLUMNS, STRUCTURE_COLUMNS, write  # noqa: E402

YEAR = 3  # 2027 is the fourth of the six year columns (2024 … 2029)
CODE = re.compile(r'(?<!\d)(\d{4})\.\s?(\d{2})\.\s?(\d{2})(?!\d)')
NUMBER = re.compile(r'^-$|^-?\d[\d.,]*$|^[.,]\d{1,2}$')
# Parliament (as in 2026) and the judiciary (the Supreme Judicial Council's own version, not the act's) are left out.
SKIP = {'0100', '0600'}
# The intelligence agency and the Financial Supervision Commission have no programme document in the bill.
WITHOUT = {'3900', '4700'}


# ---------- reading the pages ----------

def read_page(page):
    # Some tables are pasted with a slight slant, which pdfplumber takes for vertical text.
    chars = [dict(c, upright=True) if abs(c['matrix'][0]) > abs(c['matrix'][1]) else c for c in page.chars]
    words = [(w['x0'], w['x1'], (w['top'] + w['bottom']) / 2, w['text']) for w in extract_words(chars, x_tolerance=1.5, y_tolerance=2)]
    rules = [(e['x0'], e['x1'], e['top']) for e in page.edges if e['orientation'] == 'h' and e['x1'] - e['x0'] > 4]
    return {'words': words, 'rules': rules}


def read_pdf(path):
    pages = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            pages.append(read_page(page))
            page.close()
    return pages


def squash(text):
    """Letters only, lower case, Latin look-alikes and Roman numerals as Cyrillic: for finding headings."""
    return re.sub(r'[\s*:.]', '', text).lower().translate(str.maketrans('iaeopcxykmhtb', 'іаеорсхукмнтв'))


def text_lines(words):
    lines = []
    for w in sorted(words, key=lambda w: (w[2], w[0])):
        if lines and abs(lines[-1][0] - w[2]) <= 3:
            lines[-1][1].append(w)
        else:
            lines.append((w[2], [w]))
    return [(y, sorted(ws)) for y, ws in lines]


def numbers_at_end(words):
    """The numbers a line ends with; "1 234,5" and "1 234, 5" are one number."""
    out, last = [], ''
    for w in reversed(words):
        if not NUMBER.match(w[3]):
            break
        if out and re.match(r'^(\d{3}(?!\d)|[.,]\d)', last) and out[-1][0] - w[1] < 6 and re.match(r'^-?\d{1,3}$', w[3]):
            out[-1] = (w[0], out[-1][1], w[3] + out[-1][2])
        elif out and re.match(r'^\d+[.,]$', w[3]) and re.match(r'^\d{1,2}$', last) and out[-1][0] - w[1] < 6:  # "489. 9"
            out[-1] = (w[0], out[-1][1], w[3] + out[-1][2])
        else:
            out.append((w[0], w[1], w[3]))
        last = w[3]
    return out[::-1]


def find_columns(lines, count):
    """Where the value columns are, from the lines that fill all of them."""
    full = [n[-count:] for n in (numbers_at_end(ws) for _, ws in lines) if len(n) >= count]
    if not full:
        return None
    middle = lambda values: sorted(values)[len(values) // 2]
    return [(middle([n[k][0] for n in full]), middle([n[k][1] for n in full])) for k in range(count)]


def row_borders(page, columns):
    """Heights of the ruled lines that run across the table (not the background boxes behind single labels)."""
    x0, x1 = columns[0][0] - 60, columns[-1][1]
    heights = []
    for a, b, y in sorted(page['rules'], key=lambda r: r[2]):
        if heights and y - heights[-1][0] <= 1.6:
            heights[-1][1].append((a, b))
        else:
            heights.append((y, [(a, b)]))
    out = []
    for y, parts in heights:
        covered, at = 0, x0
        for a, b in sorted(parts):
            a, b = max(a, at), min(b, x1)
            if b > a:
                covered, at = covered + b - a, b
        if covered > 0.85 * (x1 - x0):
            out.append(y)
    return out


def table_rows(page, number, columns, count):
    """Rows of a page: (row number printed in front, label, values); returns the columns found as well."""
    lines = text_lines(page['words'])
    columns = find_columns(lines, count) or columns
    if not columns:
        return [], None
    centres = [(a + b) / 2 for a, b in columns]
    left = columns[0][0] - 14
    borders = row_borders(page, columns)
    bands = []
    for y, words in lines:
        label, values = list(words), []
        while label and NUMBER.match(label[-1][3]) and (label[-1][0] + label[-1][1]) / 2 > left:
            values.insert(0, label.pop())
        if label and values and re.match(r'^\d{1,3}$', label[-1][3]) and re.match(r'^\d{3}(?!\d)', values[0][3]) and values[0][0] - label[-1][1] < 4:
            values.insert(0, label.pop())  # the "1" of "1 234,5" stands left of the column
        if re.match(r'^Стр\. ?\d+ ?от', ' '.join(w[3] for w in label)) or (not label and ''.join(w[3] for w in values) == str(number)):
            continue  # page number
        band = sum(b < y for b in borders)
        if bands and bands[-1]['band'] == band and 0 < band < len(borders):
            row = bands[-1]
        else:
            row = {'band': band, 'labels': [], 'values': None}
            bands.append(row)
        if label:
            row['labels'].append(label)
        if values:
            row['values'] = row['values'] or [''] * count
            numbers = numbers_at_end(values)
            for n, (x0, x1, text) in enumerate(numbers):
                k = n if len(numbers) == count else min(range(count), key=lambda k: abs(centres[k] - (x0 + x1) / 2))
                row['values'][k] += text
    out = []
    for row in bands:
        # The row's number ("1", "ІІ.", "3.") stands in a column of its own, next to any of the label's lines.
        prefix = ''
        start = min((l[1][0] if len(l) > 1 and re.match(r'^(\d{1,2}\.?|[IІV]+\.)$', l[0][3]) else l[0][0] for l in row['labels']), default=0)
        for l in row['labels']:
            if re.match(r'^(\d{1,2}\.?|[IІV]+\.)$', l[0][3]) and (len(l) == 1 or l[0][0] < start - 4):
                prefix = l.pop(0)[3]
        label = ' '.join(w[3] for l in row['labels'] for w in l)
        if label or prefix or row['values']:
            out.append((prefix, label, row['values']))
    return out, columns


def amount(text):
    """Thousand euro ("1 234,5", "1234.5", "1,234.5") → whole euro."""
    if text in ('', '-'):
        return 0
    if ',' in text and '.' in text:
        text = text.replace(',', '')
    return round(float(text.replace(',', '.')) * 1000)


# ---------- the programmes' budget tables ----------

HEADERS = re.compile(r'^(оттях(за)?|втова?число|вт\.?ч\.?)$')
SECTION = 'администрираниразходнипараграфи'
UNFINISHED = re.compile(r'(\s(от|по|за|в|във|на|с|със|и|или|между|чрез)|[-–,])$')


def unfinished(label):
    """Whether a label must go on in the next row: it ends with a preposition, or inside quotation marks."""
    return bool(UNFINISHED.search(label)) or label.count('„') > label.count('“') + label.count('”')


def join_wrapped(rows):
    """Joins labels that wrap over several rows where the table has no ruled lines."""
    out = []
    for n, (prefix, label, values) in enumerate(rows):
        above = out[-1] if out else None
        key = squash(label)
        continues = bool(re.match(r'^([а-я(„"]|ПРБ|ЕС\b)', label)) and not HEADERS.match(key)
        open_above = above and not above['values'] and above['label'] and not HEADERS.match(squash(above['label']))
        if open_above and squash(above['label']) == SECTION:
            continues = continues and label.startswith('п')  # "по бюджета …" / "параграфи по …", not the table's own heading
            open_above = continues or not label
        if open_above and (continues or not label or unfinished(above['label'])):
            above['label'] = f'{above["label"]} {label}'.strip()
            above['values'] = values
            above['prefix'] = above['prefix'] or prefix
            above['open'] = not label  # the numbers stand beside the middle of the label
        elif above and above['open'] and not values and label:
            above['label'] = f'{above["label"]} {label}'
            above['open'] = False
        elif above and continues and not values and above['label']:
            above['label'] = f'{above["label"]} {label}'
        elif above and values is None and not above['label'] and above['values']:
            above['label'] = label  # the numbers stand a little above their label
        else:
            out.append({'prefix': prefix, 'label': label, 'values': values, 'open': False})
    return out


def programme_tables(pages):
    """Every programme's budget table, in the order of the document."""
    tables, columns, on, rows = [], None, False, []
    code = None
    for number, page in enumerate(pages, 1):
        text = ' '.join(w[3] for w in page['words'])
        if not on and 'общоведомствениразходи' not in squash(text):
            found = CODE.findall(text)
            code = '.'.join(found[-1]) if found else code
            continue
        page_rows, columns = table_rows(page, number, columns, 6)
        for prefix, label, values in page_rows:
            key = squash(label)
            if 'общоведомствениразходи' in key and not on:
                on, rows = True, []
                tables.append({'page': number, 'code': code, 'rows': rows})
            if on:
                rows.append((prefix, label, values))
            else:
                found = CODE.findall(label)
                code = '.'.join(found[-1]) if found else code
            if 'общоразходипобюджет' in key or key.startswith('численост'):
                on = 'общоразходипобюджет' in key and not values and not rows[-1][2]
    return tables


LINES = {'персонал': 'staff', 'издръжка': 'running', 'капиталовиразходи': 'capital'}


def parse_programme(table):
    p = {'page': table['page'], 'code': table['code'], 'lines': {}, 'departmental': 0, 'administered': 0, 'total': None, 'items': []}
    section = None
    for row in join_wrapped(table['rows']):
        key = squash(row['label'])
        value = amount(row['values'][YEAR]) if row['values'] else None
        if 'общоведомствениразходи' in key:
            section = 'all'
        elif 'ведомствениразходипобюджет' in key:
            p['departmental'], section = value or 0, 'departmental'
        elif 'ведомствениразходиподруги' in key:
            section = 'other'
        elif 'администрираниразходнипараграфипобюджет' in key:
            p['administered'], section = value or 0, 'administered'
        elif 'администрираниразходнипараграфиподруги' in key:
            section = 'other'
        elif 'общоадминистрирани' in key:
            section = None
        elif 'общоразходипобюджет' in key:
            p['total'], section = value or 0, None
        elif section == 'departmental' and key in LINES and LINES[key] not in p['lines']:
            p['lines'][LINES[key]] = value or 0
        elif section == 'administered' and key != SECTION and not HEADERS.match(key):
            before = amount(row['values'][YEAR - 1]) if row['values'] else 0
            p['items'].append({'name': row['label'], 'amount': value, 'before': before})
        elif section == 'departmental' and value and not HEADERS.match(key):
            raise ValueError(f'{p["code"]}: unexpected departmental line {row!r}')
    return p


# ---------- the unit's summary tables (one per year, 2024 … 2029) ----------

def summary_rows(pages, unit):
    """code → the rows of numbers printed beside it in the unit's summary tables, with the name in the label."""
    out = {}
    for page in pages:
        text = squash(' '.join(w[3] for w in page['words']))
        if unit not in text:
            continue
        rows = []
        for y, words in text_lines(page['words']):
            tail = [w for w in words if NUMBER.match(w[3]) and not CODE.match(w[3])]
            label = [w for w in words if w not in tail]
            rows.append((y, ' '.join(w[3] for w in label), [n[2] for n in numbers_at_end(tail)]))
        for k, (y, label, numbers) in enumerate(rows):
            if len(numbers) < 3 or not any(re.search(r'[.,]\d', n) for n in numbers):
                continue
            # The code may stand a line or more above or below its numbers, beside a wrapped name.
            near = sorted((abs(y - r[0]), r[1]) for r in rows if abs(y - r[0]) < 45 and CODE.search(r[1]))
            for _, other in near[:2]:
                found = CODE.search(other)
                try:
                    out.setdefault('.'.join(found.groups()), []).append([amount(n) for n in numbers])
                except ValueError:
                    pass
    return out


def printed(rows, wanted):
    """Whether one of the rows has the wanted amounts, in that order."""
    for numbers in rows:
        at = iter(numbers)
        if all(any(n == w for n in at) for w in wanted if w):
            return True
    return False


def number_rows(pages):
    """All rows of numbers outside the programmes' own tables, whatever code stands beside them."""
    out = []
    for page in pages:
        text = squash(' '.join(w[3] for w in page['words']))
        if 'общоведомствениразходи' in text:
            continue
        for _, words in text_lines(page['words']):
            tail = [w for w in words if NUMBER.match(w[3]) and not CODE.match(w[3])]
            try:
                out.append([amount(n[2]) for n in numbers_at_end(tail)])
            except ValueError:
                pass
    return out


# ---------- what the documents print wrong ----------

# (programme, field) → (printed, corrected), whole euro; each one is confirmed by at least two other printed totals.
ADJUSTMENTS = {
    # Digital transformation: I.1 is short of its own three lines, of the programme total (16 406,2) and of the summary table.
    ('7400.01.01', 'departmental'): (9_351_600, 11_768_400),
    # Health: II is misprinted; its two items, the programme total (63 254,0) and the summary table give 41 060,2.
    ('1600.02.01', 'administered'): (11_060_200, 41_060_200),
    # Culture: running costs in I.1; block I, I.1 itself and the summary table give 2 445,2.
    ('1800.02.04', 'running'): (445_200, 2_445_200),
    # Commission on the files: the total row prints 0,0 under I = 2 468,3 and an empty II.
    ('3300.01.01', 'total'): (0, 2_468_300),
    # Public oversight of auditors: "1489,97" in the total row, 1 489,9 everywhere else.
    ('8300.01.01', 'total'): (1_489_970, 1_489_900),
    # Data centre agency: I.1 and the total are 0,3 thousand short of the three lines, which equal the act.
    ('8600.01.01', 'departmental'): (71_196_600, 71_196_900),
    ('8600.01.01', 'total'): (71_196_600, 71_196_900),
}
# (programme, start of the item's name) → (printed, corrected).
ITEM_ADJUSTMENTS = {
    # Defence: II = 0,6, its only item is printed without an amount.
    ('1200.01.04', 'Разходи за членски внос'): (0, 600),
    # Agriculture: an item under II = 0,0 that no total of the programme or the unit counts.
    ('2200.04.00', 'Споразумение за изпълнение'): (323_000, 0),
}
# Departmental spending a document leaves out of its staff, running and capital lines (whole euro).
UNSPLIT = {'1800.02.03': 8_700_000}
# Raised by Parliament after the bill: programme → (whole euro, the line's name). See parliament-amendments-2027.csv.
VOTED = {'0300.04.01': (13_934_900, 'Увеличение от Народното събрание')}
# Programme codes misprinted over a table.
CODES = {
    '4600.00.00': '4600.01.01',
    '7400.03.00': '7400.00.03',  # printed right; the code the programme has in the 2026 decree, so that it keeps one
}

# Transport: the summary table is so narrow that the last amount wraps over two lines; those rows were read by eye
# (administered 167 373,9; 311 629,3; 57 907,2) and only the first two amounts are checked here.
WRAPPED = {'2300.01.01', '2300.01.02', '2300.02.01'}

# ---------- names ----------

# Units the act calls otherwise than the 2026 decree.
UNIT_CODES = {
    'Омбудсмана': '4000',
    'Министерството на икономиката, инвестициите и индустрията': '2000',
    'Комисията за отнемане на незаконно придобитото имущество': '3700',
    'Комисията за противодействие на корупцията': '8100',
    'Държавен фонд „Земеделие“': '8400',
}
# Programmes that are not in the 2026 decree, or have another name there.
PROGRAMMES = {
    '1600.01.01': 'Бюджетна програма „Държавен здравен контрол и промоция на здравето“',
    '8100.01.01': 'Бюджетна програма „Превенция и противодействие на корупцията, деклариране на имуществото и установяване на конфликт '
                  'на интереси сред лица, заемащи публични длъжности“',
}
# Programmes of 2026 whose items went to a programme with another code.
MERGED = {'1600.01.01': ('1600.01.01', '1600.01.02', '1600.01.03')}
# A document's wording of a programme's name where it differs from the decree's by more than spelling (checked by eye).
VARIANTS = {'1400.02.01': 'затвориизолациянаправонарушители'}
# ЕБК paragraphs printed as headings over the items below them: they count the same money twice.
PARAGRAPHS = {squash(p) for p in (
    'Издръжка', 'Издръжка в т.ч. издръжка', 'Други възнаграждения и плащания за персонал', 'Субсидии и др. текущи трансфери за ЮЛНЦ',
    'Членски внос и участие в нетърговски организации и дейности', 'Разходи за членски внос и участие в нетърговски организации и дейности',
    'Субсидии и други текущи трансфери за нефинансови предприятия', 'Стипендии', 'Текущи разходи', 'Капиталови разходи')}
# (programme, start of the item's name) that keep the document's words although the decree has a row like them: the
# name there is another year's (the Milano 2026 games, the old ordinance), covers less (one line of national programmes
# in each programme) or belongs to another item.
OWN_WORDS = (
    ('2500.02.01', 'Субсидии на организации'),
    ('1200.01.08', 'Разходи за подпомагане'),
    ('1600.01.01', 'Национални програми в'),
    ('1800.02.06', 'Субсидия за творчески проекти'),
)
GROUP_END = re.compile(r'в\s*т\.\s*ч\.\s*:?\s*$')
PLACEHOLDER = re.compile(r'^(\.+.*|)$')


def item_name(label):
    """The item's name without its number ("7.2.", "- ") and budget paragraph (", § 46 00"), with single spaces."""
    label = re.sub(r'\s*[,–(/]*\s*(§|параграф)\s*\d[\d\s-]*[)/]?$', '', label)
    label = re.sub(r'^\s*(\d{1,2}\.)+\s*(?=\D)', '', label)
    return re.sub(r'\s+', ' ', re.sub(r'^-\s+', '', label)).strip()


def items_of(p):
    """The administered items worth something: headings dropped, "в т.ч." parts under their item."""
    code = p['code']
    items = [dict(i, name=item_name(i['name']), amount=i['amount'] or 0, parts=[]) for i in p['items']]
    for (programme, start), (found, right) in ITEM_ADJUSTMENTS.items():
        if programme == code:
            (item,) = [i for i in items if i['name'].startswith(start)]
            fixed((programme, start), item, 'amount', found, right)
    items = [i for i in items if i['amount'] and not PLACEHOLDER.match(i['name'])]
    excess = sum(i['amount'] for i in items) - p['administered']
    # "…, в т.ч.": the parts follow the item, and the item is what counts.
    for n, item in enumerate(items):
        if excess and GROUP_END.search(item['name']):
            run = 0
            for k in range(n + 1, len(items)):
                run += items[k]['amount']
                if run == excess and run <= item['amount']:
                    item['parts'] = items[n + 1:k + 1]
                    return items[:n + 1] + items[k + 1:]
    if excess:
        headings = [i for i in items if squash(i['name']) in PARAGRAPHS]
        found = [c for r in range(1, len(headings) + 1) for c in itertools.combinations(headings, r) if sum(i['amount'] for i in c) == excess]
        if len(found) != 1:
            raise ValueError(f'{code}: administered items are {excess} more than II., and {len(found)} sets of headings explain it')
        items = [i for i in items if not any(i is h for h in found[0])]
    return items


APPLIED = set()


def fixed(key, holder, field, found, right):
    if holder[field] != found:
        raise ValueError(f'{key}: expected the printed {found}, found {holder[field]}')
    holder[field] = right
    APPLIED.add(key)


def programmes_of(pages, unit_total):
    """The unit's programmes, corrected and checked line by line."""
    out = []
    for table in programme_tables(pages):
        p = parse_programme(table)
        p['code'] = CODES.get(p['code'], p['code'])
        out.append(p)
    # Some documents end with the same table for the whole unit, under the last programme's code.
    repeated = [p for p in out if p['total'] == unit_total]
    if len(out) > 1 and len(repeated) == 1 and sum(p['total'] for p in out if p is not repeated[0]) > 0:
        out.remove(repeated[0])
    for p in out:
        for (code, field), (found, right) in ADJUSTMENTS.items():
            if code == p['code']:
                fixed((code, field), p['lines'] if field in LINES.values() else p, field, found, right)
        p['items'] = items_of(p)
        departmental = sum(p['lines'].values()) + UNSPLIT.get(p['code'], 0)
        administered = sum(i['amount'] for i in p['items'])
        check(departmental == p['departmental'], f'{p["code"]}: departmental lines {departmental} ≠ I.1 {p["departmental"]}')
        check(administered == p['administered'], f'{p["code"]}: administered items {administered} ≠ II. {p["administered"]}')
        check(departmental + administered == p['total'], f'{p["code"]}: I.1 + II. {departmental + administered} ≠ total {p["total"]}')
    codes = [p['code'] for p in out]
    if len(set(codes)) != len(codes):
        raise ValueError(f'programmes printed twice: {sorted(c for c in codes if codes.count(c) > 1)}')
    return sorted(out, key=lambda p: p['code'])


ISSUES, NOTES = [], []


def check(ok, message):
    if not ok:
        ISSUES.append(message)


# ---------- names from the decree ----------

def plain(text):
    """For comparing names: no quotes, numbers of rows, dashes, spaces or case."""
    return re.sub(r'[^а-я0-9]', '', squash(text).replace('ѝ', 'и').replace('й', 'и'))


def norm_area(name):
    return plain(re.sub(r'\(общо\)|,?\s*в\s*т\.\s*ч\.\s*:?', '', name))


def read_rows(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


class Decree:
    """The names of an earlier decree's programmes and items, with their short and English versions."""

    def __init__(self, prefix):
        self.structure = {r['code']: r for r in read_rows(f'{prefix}-programmes.csv')}
        self.items, self.groups = {}, {}
        for r in read_rows(f'{prefix}-programme-lines.csv'):
            if r['line'] == 'administered' and not r['derived']:
                self.items.setdefault(r['programme_code'], []).append({**r, 'amount': int(r['amount_EUR'])})
                if r['group_bg']:
                    self.groups.setdefault(r['programme_code'], []).append(r)

    def item(self, code, name, before):
        """The decree's row for an item: the only one of that amount for 2026, or one of (nearly) the same words."""
        rows = [r for c in MERGED.get(code, (code,)) for r in self.items.get(c, [])]
        same = [r for r in rows if before and r['amount'] == before]
        if len({r['name_bg'] for r in same}) == 1:
            return same[0]
        return closest(name, same or rows, 'name_bg')

    def group(self, code, name):
        return closest(name, self.groups.get(code, []), 'group_bg')


def closest(name, rows, column):
    like = lambda r: difflib.SequenceMatcher(None, plain(name), plain(r[column]), autojunk=False).ratio()
    best = max(rows, key=like, default=None)
    return best if best and like(best) >= 0.8 else None


# ---------- the two files ----------

def read_act(path):
    """unit name → [(area, whole euro)], whole euro; only the numbered areas, not what is listed under them."""
    units = {}
    for r in read_rows(path):
        unit = units.setdefault(r['spending_unit'], {'areas': [], 'total': 0})
        value = round(float(r['amount_thousand_EUR']) * 1000)
        if r['policy_area_or_program'].startswith('Всичко'):
            unit['total'] = value
        elif re.fullmatch(r'\d+\.', r['row_no']):
            unit['areas'].append((r['policy_area_or_program'], value))
    return units


def extract(folder, prefix):
    decree = Decree(f'{os.path.dirname(prefix)}/../budget-2026/state-budget-2026')
    act = {}
    names = {norm_area(r['name_bg']): code for code, r in decree.structure.items() if r['level'] == 'unit'}
    for name, unit in read_act(f'{prefix}-spending-units.csv').items():
        code = UNIT_CODES.get(name) or names.get(norm_area(name))
        if code and code not in WITHOUT:
            act[code] = {'name': name, **unit}
    files = {f[:4]: os.path.join(folder, f) for f in sorted(os.listdir(folder)) if re.match(r'^\d{4}.*\.pdf$', f) and f[:4] not in SKIP}
    if set(files) != set(act):
        raise ValueError(f'documents without a unit in the act {sorted(set(files) - set(act))}, units without a document {sorted(set(act) - set(files))}')
    with ProcessPoolExecutor(max_workers=4) as pool:
        documents = dict(zip(files, pool.map(read_pdf, files.values())))

    structure, lines = [], []
    for code, pages in documents.items():
        voted = {c: v for c, v in VOTED.items() if c.startswith(code)}
        unit = act[code]
        programmes = programmes_of(pages, unit['total'] - sum(v for v, _ in voted.values()))
        text = plain(' '.join(' '.join(w[3] for w in ws) for page in pages for _, ws in text_lines(page['words'])))
        beside, anywhere = summary_rows(pages, code), number_rows(pages)
        for p in programmes:
            wanted = (p['total'], p['departmental'], p['administered'])
            if p['total'] and not printed(beside.get(p['code'], []), wanted):
                wanted = wanted[:2] if p['code'] in WRAPPED else wanted
                check(printed(anywhere, wanted), f'{p["code"]}: {wanted} is not in the unit\'s summary table')
                NOTES.append(f'{p["code"]}: found in the summary table without its code beside it')
            name = PROGRAMMES.get(p['code']) or decree.structure.get(p['code'], {}).get('name_bg')
            if not name:
                raise ValueError(f'{p["code"]}: a programme without a name, add it to PROGRAMMES')
            title = plain(re.sub(r'^Бюджетна програма', '', name))
            if title not in text and VARIANTS.get(p['code'], title) not in text:
                check(False, f'{p["code"]}: the document does not call it {name}')
            p['name'] = name
            extra = voted.get(p['code'])
            p['value'] = p['total'] + (extra[0] if extra else 0)

        # Areas in the order of the codes, each equal to an area of the act.
        structure.append({'unit_code': code, 'code': code, 'level': 'unit', 'name_bg': unit['name'], 'amount': unit['total']})
        left = list(unit['areas'])
        areas = {}
        for p in programmes:
            standalone = p['name'].startswith('Бюджетна програма') and (p['code'].endswith('.00') or p['code'][5:7] == '00')
            p['policy'] = p['code'] if standalone else p['code'][:7] + '.00'
            areas.setdefault(p['policy'], []).append(p)
        for policy, members in areas.items():
            value = sum(p['value'] for p in members)
            before = decree.structure.get(policy, {}).get('name_bg', '')
            found = [a for a in left if norm_area(a[0]) == norm_area(before)] or [a for a in left if a[1] == value]
            if len(found) != 1:
                raise ValueError(f'{policy}: {len(found)} areas of the act fit {before!r} {value}')
            (name, voted_value), = found
            left.remove(found[0])
            check(value == voted_value, f'{policy} {name}: programmes {value}, the act {voted_value}')
            name = re.sub(r'\s*\(общо\)|,?\s*в\s*т\.\s*ч\.\s*:?\s*$', '', name)
            structure.append({'unit_code': code, 'code': policy, 'level': 'policy', 'name_bg': name, 'amount': value})
            if members[0]['policy'] != members[0]['code']:
                structure += [{'unit_code': code, 'code': p['code'], 'level': 'programme', 'name_bg': p['name'], 'amount': p['value']} for p in members]
        check(not left, f'{code}: areas of the act without programmes: {left}')
        check(sum(p['value'] for p in programmes) == unit['total'], f'{code}: programmes {sum(p["value"] for p in programmes)}, the act {unit["total"]}')

        for p in programmes:
            lines += programme_lines(code, p, decree, voted.get(p['code']))
    unused = (set(ADJUSTMENTS) | set(ITEM_ADJUSTMENTS)) - APPLIED
    if unused:
        raise ValueError(f'corrections not applied: {sorted(unused)}')
    return structure, lines


LABELS = {'staff': 'Персонал', 'running': 'Издръжка', 'capital': 'Капиталови разходи'}


def programme_lines(unit, p, decree, voted):
    out = []
    row = lambda **kw: out.append({'unit_code': unit, 'policy_code': p['policy'], 'programme_code': p['code'], 'group_bg': '', 'derived': '', **kw})
    for line, label in LABELS.items():
        if p['lines'].get(line):
            row(line=line, item_no='', name_bg=label, amount=p['lines'][line])
    if p['code'] in UNSPLIT:
        row(line='unsplit', item_no='', name_bg='Ведомствени разходи без разбивка', amount=UNSPLIT[p['code']], derived='unsplit')
    n, k, above = 0, 0, None  # item, part, the item the part belongs to
    for item in p['items']:
        if item['parts']:
            n, above = n + 1, None
            r = decree.group(p['code'], item['name'])
            group = {c: r[c] for c in GROUP} if r else {'group_bg': item['name']}
            for k, part in enumerate(item['parts'], 1):
                row(line='administered', item_no=f'{n}.{k}', amount=part['amount'], **{**named(p['code'], part, decree), **group})
            rest = item['amount'] - sum(part['amount'] for part in item['parts'])
            if rest:
                row(line='administered', item_no=f'{n}.{len(item["parts"]) + 1}', name_bg='Други', amount=rest, derived='remainder', **group)
            continue
        names = named(p['code'], item, decree)
        # The film subsidies: the document prints their heading without an amount, the decree has the three under it.
        if names.get('group_bg'):
            n, k = (n, k + 1) if above == names['group_bg'] else (n + 1, 1)
        else:
            n += 1
        above = names.get('group_bg')
        row(line='administered', item_no=f'{n}.{k}' if above else str(n), amount=item['amount'], **names)
    if voted:
        row(line='administered', item_no=str(n + 1), name_bg=voted[1], amount=voted[0], derived='voted')
    return out


GROUP = ('group_bg', 'group_short_bg', 'group_en')


def named(code, item, decree):
    """The item's names: the decree's when it is the same item, else as printed."""
    row = None if any(code == c and item['name'].startswith(start) for c, start in OWN_WORDS) else decree.item(code, item['name'], item['before'])
    MATCHES.append((code, item['amount'], item['before'], item['name'], row and row['name_bg']))
    if not row:
        return {'name_bg': item['name']}
    return {c: row[c] for c in ('name_bg', 'short_bg', 'name_en', *(GROUP if row['group_bg'] else ()))}


MATCHES = []  # how each printed item was named, for reading through


def fill_names(rows, key, columns, *sources):
    """Fills in the short and English names from the first source that has the row."""
    for source in sources:
        known = {key(r): r for r in source}
        for r in rows:
            found = known.get(key(r), {})
            if not any(r.get(c) for c in columns):
                r.update({c: found.get(c, '') for c in columns})


def main():
    folder, prefix = sys.argv[1], sys.argv[2]
    structure, lines = extract(folder, prefix)
    if ISSUES:
        sys.exit('Amounts that do not match:\n  ' + '\n  '.join(ISSUES))
    paths = {k: f'{prefix}-{k}.csv' for k in ('programmes', 'programme-lines')}
    before = {k: read_rows(p) if os.path.exists(p) else [] for k, p in paths.items()}
    decrees = [f'{os.path.dirname(prefix)}/../budget-{y}/state-budget-{y}-' for y in (2026, 2025)]
    fill_names(structure, lambda r: (r['code'], plain(r['name_bg'])), ('short_bg', 'name_en'),
               *(read_rows(f'{d}programmes.csv') for d in decrees), before['programmes'])
    key = lambda r: (r['programme_code'], r['line'], r.get('group_bg', ''), r['name_bg'])
    fill_names(lines, key, ('short_bg', 'name_en'), read_rows(f'{decrees[0]}programme-lines.csv'), before['programme-lines'])
    fill_names([r for r in lines if r['group_bg']], key, ('group_short_bg', 'group_en'), before['programme-lines'])
    for r in lines:
        if r['line'] in ENGLISH:
            r['name_en'] = ENGLISH[r['line']]
        elif r['derived'] == 'remainder':
            r['name_en'] = 'Other'
    write(paths['programmes'], STRUCTURE_COLUMNS, structure, 'EUR')
    write(paths['programme-lines'], LINE_COLUMNS, lines, 'EUR')
    if '-v' in sys.argv:
        for code, amount_eur, amount_2026, name, used in MATCHES:
            print(f'{code} {amount_eur} [{amount_2026}] {name}\n    -> {used}')
    for note in NOTES:
        print(note)
    units = [s for s in structure if s['level'] == 'unit']
    print(f'{len(units)} units, {sum(1 for s in structure if s["level"] == "policy")} areas, '
          f'{len({l["programme_code"] for l in lines})} programmes with money, {len(lines)} lines, {sum(u["amount"] for u in units):,} EUR')
    blank = [f'{r["programme_code"]}: {r["name_bg"]}' for r in lines if not r.get('name_en') or r['group_bg'] and not r.get('group_en')]
    blank += [f'{r["code"]}: {r["name_bg"]}' for r in structure if not r.get('name_en')]
    if blank:
        print('Without an English name, to be written in by hand:\n  ' + '\n  '.join(blank))


ENGLISH = {'staff': 'Staff costs', 'running': 'Running costs', 'capital': 'Capital spending'}


if __name__ == '__main__':
    main()
