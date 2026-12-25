#!/usr/bin/env python3
"""The budget tables of the health insurance fund (НЗОК) and of state social
security (ДОО) from the State Gazette's HTML of their yearly budget acts, and the
cash benefits by type from the memorandum to the ДОО bill (.docx).

  python3 -P scripts/extract/fund_acts.py nhif data/cache/nhif-2027/nhif-2027.html 2027 data/sources/budget-2027/nhif-2027-tables.csv
  python3 -P scripts/extract/fund_acts.py social data/cache/doo-2027/doo-2027.html 2027 data/sources/budget-2027/social-security-2027-tables.csv
  python3 -P scripts/extract/fund_acts.py benefits data/cache/doo-2027/26RH870pr.2.docx 2027 data/sources/budget-2027/social-security-2027-benefits.csv

The tables keep the act's row numbers, because scripts/budgetPlan.ts looks a row up
by its number: table_idx, article, paragraph, caption, row_no, label, value_kEUR.
Only the tables of money are taken (НЗОК: art. 1; ДОО: art. 1–8, annex 4 — the
Teachers' Pension Fund — and annex 5), not the lists of medicines, insurable
incomes and contribution rates.

Checks, stopping on any failure: the total in every caption equals the table's
first row; every numbered row with numbered parts that are not "в т.ч." (of which)
is their sum; the ДОО's consolidated pensions and benefits are the sums of the
funds'; the benefits by type do not exceed the act's total by more than rounding.
"""

import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from zdb_pdf import amount, clean, is_amount, r1, stream  # noqa: E402

COLUMNS = ['table_idx', 'article', 'paragraph', 'caption', 'row_no', 'label', 'value_kEUR']
NUMBER = r'(?:[IVX]+\.|\d+(?:\.\d+)*\.)'

# Benefits by type: the words at the start of the memorandum's bullets.
BENEFITS = [
    'Обезщетения за временна неработоспособност поради общо заболяване',
    'Обезщетения за бременност и раждане',
    'Обезщетения за отглеждане на дете до двегодишна възраст',
    'Обезщетения за осиновяване на дете до петгодишна възраст',
    'Обезщетения за отглеждане на дете до осемгодишна възраст от бащата/осиновителя',
    'Обезщетения за трудова злополука и професионална болест',
    'Парични обезщетения за безработица',
    'Финансиране на дейността по профилактика и рехабилитация',
    'Еднократни помощи при смърт на осигуреното лице',
]


def table_rows(rows):
    """(number, label, amount) of a table; a row whose amount was set on a line of its own is joined with it."""
    joined = []
    for row in rows:
        row = [clean(c) for c in row]
        if len(row) == 1 and is_amount(row[0]) and joined and not is_amount(joined[-1][-1]):
            joined[-1].append(row[0])
        else:
            joined.append(row)
    out = []
    for row in joined:
        if len(row) < 2 or not is_amount(row[-1]):
            continue
        numbered = len(row) > 2 and re.fullmatch(NUMBER, row[0])
        # "I. РАЗХОДИ" in one cell (annex 4) keeps its number in the label, as in the act.
        out.append((row[0] if numbered else '', ' '.join(row[1:-1] if numbered else row[:-1]), amount(row[-1])))
    return out


def tables(path):
    """[{article, paragraph, caption, rows}] of an act's tables of money."""
    out, article, caption, paragraph = [], '', '', ''
    for item in stream(path):
        if item['kind'] == 'text':
            text = item['text']
            m = re.match(r'^Чл\. (\d+)\. ?(?:\((\d+)\))?', text)
            if m:
                article, paragraph = m.group(1), m.group(2) or ''
            elif re.match(r'^Приложение № \d+', text):
                article, paragraph = re.match(r'^Приложение № \d+', text).group(0), ''
            elif re.match(r'^\((\d+)\)', text):
                paragraph = re.match(r'^\((\d+)\)', text).group(1)
            caption = text
            continue
        rows = table_rows(item['rows'])
        if rows:
            out.append({'article': article, 'paragraph': paragraph, 'caption': caption, 'rows': rows})
    return out


def check_sums(table, what):
    values = {no: v for no, _, v in table['rows'] if no}
    labels = {no: label for no, label, _ in table['rows'] if no}
    for no, value in values.items():
        depth = no.count('.')
        parts = [n for n in values if no[0].isdigit() and n.startswith(no) and n.count('.') == depth + 1 and not labels[n].startswith('в т.ч.')]
        if parts and r1(sum(values[n] for n in parts)) != r1(value):
            raise ValueError(f'{what}: row {no} is {value:,.1f}, its parts {sum(values[n] for n in parts):,.1f}')
    first = table['rows'][0]
    if first[0] in ('I.', 'II.'):
        top = [n for n in values if re.fullmatch(r'\d+\.', n)]
        if r1(sum(values[n] for n in top)) != r1(first[2]):
            raise ValueError(f'{what}: {first[1]} {first[2]:,.1f}, its parts {sum(values[n] for n in top):,.1f}')
        m = re.search(r'на обща сума ([\d ]+(?:,\d)?) хил\.', table['caption'])
        if not m or r1(amount(m.group(1))) != r1(first[2]):
            raise ValueError(f'{what}: the caption says {m and m.group(1)}, the table {first[2]:,.1f}')


def row(table, no):
    return next((v for n, _, v in table['rows'] if n == no), 0.0)


def write(path, header, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)
    print(f'  {len(rows)} rows → {path}')


def write_tables(path, found):
    write(path, COLUMNS, [[i, t['article'], t['paragraph'], t['caption'], no, label, f'{value:.1f}'] for i, t in enumerate(found, 1) for no, label, value in t['rows']])


def nhif(path, year, target):
    found = [t for t in tables(path) if t['article'] == '1']
    if len(found) != 2 or str(year) not in found[0]['caption']:
        raise ValueError(f'art. 1: {len(found)} tables of money')
    for t in found:
        check_sums(t, f'art. 1({t["paragraph"]})')
    if found[0]['rows'][0][2] != found[1]['rows'][0][2]:
        raise ValueError('revenue ≠ expenditure')
    print(f'НЗОК {year}: {found[1]["rows"][0][2]:,.1f} thousand EUR')
    write_tables(target, found)


def social(path, year, target):
    found = [t for t in tables(path) if t['article'] in [str(n) for n in range(1, 9)] or t['article'] in ('Приложение № 4', 'Приложение № 5')]
    for t in found:
        if t['article'].isdigit():
            check_sums(t, f'art. {t["article"]}({t["paragraph"]})')
    spending = {t['article']: t for t in found if t['paragraph'] == '2'}
    if sorted(spending) != [str(n) for n in range(1, 9)]:
        raise ValueError(f'expenditure tables of articles {sorted(spending)}')
    for line, name in (('1.1.', 'pensions'), ('1.2.', 'benefits'), ('1.3.', 'services')):
        funds = sum(row(t, line) for n, t in spending.items() if n != '1')
        if r1(funds) != r1(row(spending['1'], line)):
            raise ValueError(f'{name}: consolidated {row(spending["1"], line):,.1f}, the funds {funds:,.1f}')
    teachers = next(t for t in found if t['article'] == 'Приложение № 4')
    pensions = {label: v for _, label, v in teachers['rows'] if re.match(r'^(Пенсии|Добавки)', label)}
    if r1(pensions['Пенсии']) != r1(sum(v for k, v in pensions.items() if k != 'Пенсии')):
        raise ValueError(f'annex 4: {pensions}')
    print(f'ДОО {year}: {spending["1"]["rows"][0][2]:,.1f} thousand EUR; pensions {row(spending["1"], "1.1."):,.1f}, benefits {row(spending["1"], "1.2."):,.1f}; '
          f"Teachers' Pension Fund {pensions['Пенсии']:,.1f}")
    write_tables(target, found)


def benefits(path, year, target):
    texts = [clean(i['text']).lstrip('•- ').strip() for i in stream(path) if i['kind'] == 'text']
    start = next(i for i, x in enumerate(texts) if x.startswith('Разходите за основните групи краткосрочни обезщетения'))
    total = next(float(m.group(1).replace(' ', '').replace(',', '.')) for x in texts if (m := re.search(rf'За {year} г\. общият разход за парични обезщетения и помощи възлиза на ([\d ]+,\d) млн\. евро', x)))
    source = f'Мотиви към законопроекта за бюджета на ДОО за {year} г. (РМС № 870/16.11.2026, приложение към т. 2)'
    rows = []
    for item in BENEFITS:
        text = next((x for x in texts[start:start + 12] if x.startswith(item)), None)
        if text is None:
            raise ValueError(f'no bullet "{item}"')
        m = re.search(r'(?:–|възлизат на) ([\d ]+,\d) млн\. евро', text)
        # The site's name for the type is the one of the earlier years ("Профилактика и рехабилитация").
        name = re.split(r' – ', text)[0]
        name = 'Профилактика и рехабилитация' if name.startswith('Финансиране') else name
        rows.append([name, m.group(1).replace(' ', '').replace(',', '.'), source])
    listed = round(sum(float(r[1]) for r in rows), 1)
    if not -0.5 <= total - listed <= 1.0:
        raise ValueError(f'benefits by type {listed}, total {total}')
    print(f'Benefits {year}: {listed} of {total} m EUR by type')
    write(target, ['item', 'value_mEUR', 'source'], rows)


if __name__ == '__main__':
    {'nhif': nhif, 'social': social, 'benefits': benefits}[sys.argv[1]](sys.argv[2], int(sys.argv[3]), sys.argv[4])
