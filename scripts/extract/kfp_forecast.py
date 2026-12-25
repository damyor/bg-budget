#!/usr/bin/env python3
"""Extracts the consolidated fiscal programme (КФП) tables of the updated
medium-term budget forecast 2027–2029 — the explanatory memorandum to the 2027
State Budget bill, approved with it by Council of Ministers decision РМС № 868 of
16.11.2026 (.docx on strategy.bg):

- Table III-1, КФП expenditure by function and sub-function (reserve distributed,
  without the EU contribution), million EUR and % of GDP, 2026–2029
  → kfp-2027-by-function.csv
- Tables II-1 and II-2, the КФП's main indicators and its national budget
  → kfp-main-indicators.csv, kfp-national-budget.csv
- Annex 4, the expenditure ceilings of the budget organisations 2027–2029
  (ministries, agencies, the social security funds and the NHIF), thousand EUR
  → expenditure-ceilings-2027-2029.csv
- Annex 6, the transfers to public media, the Academy of Sciences and the state
  universities, thousand EUR → transfers-universities-media.csv

  python3 -P scripts/extract/kfp_forecast.py \
      data/cache/bill-2027/26RH868pr.2.docx data/cache/bill-2027/26RH868pr.1.docx data/sources/budget-2027

The second file is the bill: the ceilings of annex 4 must equal its units'
expenditure. Stops when a sub-function does not add up to its function, when the
functions do not add up to the expenditure of Table II-1 (or interest and
non-interest expenditure do not match), or when a table is not where it is
expected. Needs python-docx (`-P` keeps the user site-packages).
"""

import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from zdb_pdf import amount, articles, fix_cyrillic, paragraph, rows_between, split_versions, stream, text_of, value_of  # noqa: E402

COLUMNS_III1 = ['2026_expected', '2027_bill', '2028_forecast', '2029_forecast']
COLUMNS_II = ['2025_report', '2026_expected', '2027_bill', '2028_forecast', '2029_forecast']


def fail(message):
    sys.exit(f'✗ {message}')


def table(items, *head):
    """Rows of the one table whose first row starts with these cells, without the header rows (no amounts or percentages)."""
    found = [item['rows'] for item in items if item['kind'] == 'table' and item['rows'] and item['rows'][0][: len(head)] == list(head)]
    if len(found) != 1:
        fail(f'table "{" | ".join(head)}": {len(found)} found, expected 1')
    return [r for r in found[0] if any(re.search(r'\d,\d', c) for c in r)]


# ---------- Table III-1 ----------

def by_function(items):
    rows = []
    for cells in table(items, 'ПОКАЗАТЕЛИ', 'млн. евро', '% от БВП'):
        if len(cells) != 9:
            fail(f'Table III-1: {len(cells)} cells in {cells}')
        label = fix_cyrillic(cells[0])
        rows.append(dict(
            level='subfunction' if label.startswith('-') else 'function',
            name=label.lstrip('- '),
            values=[amount(c) for c in cells[1:5]],
            pct=[c.rstrip('%').replace(',', '.') for c in cells[5:]],
        ))
    return rows


def check_functions(rows, expenditure, interest):
    """Sub-functions add up to their function, functions to Table II-1's expenditure."""
    function = None
    subs = {}
    for r in rows:
        if r['level'] == 'function':
            function = r
            subs[r['name']] = []
        else:
            subs[function['name']].append(r)
    for r in rows:
        if r['level'] != 'function' or not subs[r['name']]:
            continue
        for i, col in enumerate(COLUMNS_III1):
            total = sum(s['values'][i] for s in subs[r['name']])
            if abs(total - r['values'][i]) > 0.1 * len(subs[r['name']]):
                fail(f'Table III-1 {col}: sub-functions of "{r["name"]}" add up to {total:.1f}, not {r["values"][i]}')
    functions = [r for r in rows if r['level'] == 'function']
    if len(functions) != 9:
        fail(f'Table III-1: {len(functions)} functions, expected 9')
    for i, col in enumerate(COLUMNS_III1):
        total = sum(r['values'][i] for r in functions)
        if abs(total - expenditure[i]) > 0.5:
            fail(f'Table III-1 {col}: functions add up to {total:.1f}, Table II-1 "Разходи" {expenditure[i]}')
        unclassified = functions[-1]
        if not unclassified['name'].startswith('Р-ди некласифицирани') or abs(unclassified['values'][i] - interest[i]) > 0.05:
            fail(f'Table III-1 {col}: "{unclassified["name"]}" {unclassified["values"][i]} ≠ interest {interest[i]}')
        print(f'  {col}: 9 functions = {total:.1f} = Table II-1 expenditure {expenditure[i]}')


# ---------- Tables II-1 and II-2 ----------

def indicator_table(items, head):
    rows, last = [], None
    for cells in table(items, head):
        if len(cells) != 6:
            fail(f'{head}: {len(cells)} cells in {cells}')
        label = fix_cyrillic(cells[0])
        if all(c.endswith('%') for c in cells[1:]):
            rows.append(dict(indicator=f'{last} ({label})', unit='pctGDP', values=[c.rstrip('%').replace(',', '.') for c in cells[1:]]))
        else:
            last = label
            rows.append(dict(indicator=label, unit='mEUR', values=[str(amount(c)) for c in cells[1:]]))
    return rows


def indicator(rows, name):
    row = next((r for r in rows if r['indicator'] == name), None)
    if row is None:
        fail(f'indicator "{name}" not found')
    return [float(v) for v in row['values']]


# ---------- Annexes 4 and 6 ----------

def ceilings(items):
    rows = []
    # Annexes 4 and 5 have the same header: annex 4 is the long one (annex 5: the National Assembly and the judiciary).
    found = [item['rows'] for item in items if item['kind'] == 'table' and item['rows'][0][:2] == ['№', 'Бюджетни организации'] and len(item['rows']) > 10]
    if len(found) != 1:
        fail(f'Annex 4: {len(found)} tables, expected 1')
    for cells in found[0][1:]:
        numbered = re.fullmatch(r'\d+\.?', cells[0]) is not None
        if len(cells) != (5 if numbered else 4):
            fail(f'Annex 4: unexpected row {cells}')
        rows.append([cells[0].rstrip('.') if numbered else '', fix_cyrillic(cells[-4]), *[f'{amount(c):.1f}' for c in cells[-3:]]])
    numbers = [r for r in rows if r[0]]
    if [int(r[0]) for r in numbers] != list(range(1, 50)) or not numbers[-1][1].startswith('Национална здравноосигурителна каса'):
        fail(f'Annex 4: {len(numbers)} numbered rows, expected 1–49 ending with the NHIF')
    return rows


def check_ceilings(rows, bill):
    """The ceilings of the state-budget organisations equal their expenditure in the bill (art. 2–48, para. 1, row II)."""
    government, _, _ = split_versions(stream(bill))
    spending = {round(value_of(rows_between(items, 1, paragraph(items, 2, 'Утвърждава')), 'II.', 'РАЗХОДИ'), 1)
                for n, items in articles(government).items() if n > 1 and re.match(r'^Чл\. \d+\. \(1\) Приема бюджета на ', text_of(items))}
    funds = ('Национален осигурителен институт', 'Фонд „Гарантирани', 'Учителски пенсионен фонд', 'Национална здравноосигурителна каса')
    for r in rows:
        if r[0] and not r[1].startswith(funds) and float(r[2]) not in spending:
            fail(f'Annex 4: {r[1]} {r[2]} is no unit total of the bill')
    print(f'  Annex 4: the {sum(1 for r in rows if r[0] and not r[1].startswith(funds))} state-budget organisations equal their totals in the bill')


def transfers(items):
    rows = []
    for cells in table(items, '№', 'Бюджетни взаимоотношения (трансфери)'):
        numbered = re.fullmatch(r'\d(\.\d)?', cells[0]) is not None
        if len(cells) != (5 if numbered else 4):
            fail(f'Annex 6: unexpected row {cells}')
        rows.append([cells[0].replace('.', ',') if numbered else '', fix_cyrillic(cells[-4]), *cells[-3:]])
    if len(rows) != 10:
        fail(f'Annex 6: {len(rows)} rows, expected 10')
    total, academy, universities = (amount(rows[i][2]) for i in (5, 6, 7))
    if abs(academy + universities - total) > 0.05:
        fail(f'Annex 6: {academy} + {universities} ≠ {total}')
    return rows


def write(out_dir, name, header, rows):
    with open(os.path.join(out_dir, name), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)
    print(f'✓ {name}: {len(rows)} rows')


def main():
    forecast, bill, out_dir = sys.argv[1:4]
    items = stream(forecast)

    main_rows = indicator_table(items, 'КФП млн. евро')
    national_rows = indicator_table(items, 'КФП НАЦИОНАЛЕН БЮДЖЕТ млн. евро')
    for name, rows in [('kfp-main-indicators.csv', main_rows), ('kfp-national-budget.csv', national_rows)]:
        write(out_dir, name, ['indicator', 'unit', *COLUMNS_II], [[r['indicator'], r['unit'], *r['values']] for r in rows])

    spending = indicator(main_rows, 'Разходи')
    interest = indicator(main_rows, 'Лихви')
    total_with_eu = indicator(main_rows, 'ОБЩО РАЗХОДИ И ВНОСКА В БЮДЖЕТА НА ЕС')
    eu = indicator(main_rows, 'Вноска в общия бюджет на ЕС')
    non_interest = indicator(main_rows, 'Нелихвени разходи')
    for i, col in enumerate(COLUMNS_II):
        if abs(spending[i] + eu[i] - total_with_eu[i]) > 0.15:
            fail(f'Table II-1 {col}: expenditure + EU contribution ≠ total')
        if abs(non_interest[i] + interest[i] - spending[i]) > 0.15:
            fail(f'Table II-1 {col}: non-interest + interest ≠ expenditure')

    rows = by_function(items)
    check_functions(rows, spending[1:], interest[1:])
    function, out = None, []
    for r in rows:
        if r['level'] == 'function':
            function = r['name']
        out.append([r['level'], function, r['name'] if r['level'] == 'subfunction' else '', *[f'{v:.1f}' for v in r['values']], *r['pct']])
    write(out_dir, 'kfp-2027-by-function.csv', ['level', 'function', 'subfunction', *[f'{c}_mEUR' for c in COLUMNS_III1], *[f'{c[:4]}_pctGDP' for c in COLUMNS_III1]], out)

    rows4 = ceilings(items)
    check_ceilings(rows4, bill)
    write(out_dir, 'expenditure-ceilings-2027-2029.csv', ['no', 'organisation', '2027_kEUR', '2028_kEUR', '2029_kEUR'], rows4)
    write(out_dir, 'transfers-universities-media.csv', ['№', 'Бюджетни взаимоотношения (трансфери)', '2027 г.', '2028 г.', '2029 г.'], transfers(items))


if __name__ == '__main__':
    main()
