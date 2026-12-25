#!/usr/bin/env python3
"""What the National Assembly changed in the money of the State Budget bill: the
bill approved by the Council of Ministers (.docx, РМС № 868/2026 for 2027) against
the adopted act (State Gazette HTML).

  python3 -P scripts/extract/budget_amendments.py data/cache/bill-2027/26RH868pr.1.docx \
      data/cache/zdb-2027/zdb-2027.html 2027 data/sources/budget-2027/parliament-amendments-2027.csv

Why: the КФП by function (Table III-1 of the forecast) belongs to the bill. Until
the Ministry of Finance publishes a table for the act, "Budget 2027" is that table
plus these changes (scripts/lib/kfp.ts, amendPlan).

One row per amount that changed, thousand EUR:
  scope = revenue      art. 1(1) I.
          unit         an area of a spending unit's budget (art. 2–48, para. 2)
          central      art. 1(2) II. less all the units: the central budget's own spending
          municipal    a type of transfer to the municipalities (art. 52)
  kfp_function, kfp_subfunction: the КФП box of the change, where it is certain
  (KFP below, written by hand); blank where the documents do not say.

Checks, stopping on any failure: the changes in spending and in transfers to
municipalities add up to the change in revenue (the balance of art. 1(3) and
everything else in art. 1 stay the same); the municipal types add up to
"Общините" in art. 1(2); every unit's total changes by as much as its areas.
"""

import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from spending_units import area_rows, check_unit, unit_budget  # noqa: E402
from zdb_pdf import amount, articles, paragraph, r1, rows_between, split_versions, stream, text_of, value_of  # noqa: E402

COLUMNS = ['scope', 'article', 'item_bg', 'bill_kEUR', 'act_kEUR', 'change_kEUR', 'kfp_function', 'kfp_subfunction']

# The КФП box of a changed area, by article and the area's name.
KFP = {
    (6, 'Политика в областта на правото на вероизповедание'): ('Култура, спорт, почивни дейности и религиозно дело', 'религиозно дело'),
}
# The municipal transfer types and the words before their amounts in the article's text; the last one may be missing.
MUNICIPAL = [
    ('Обща субсидия за делегираните от държавата дейности', r'обща субсидия за делегираните от държавата дейности'),
    ('Обща изравнителна субсидия', r'обща изравнителна субсидия'),
    ('Трансфер за зимно поддържане и снегопочистване на общински пътища', r'снегопочистване на общински пътища'),
    ('Целева субсидия за капиталови разходи', r'целева субсидия за капиталови разходи'),
    ('Трансфери за други целеви разходи за местни дейности', r'трансфери за други целеви разходи за местни дейности'),
]


def read(path, year):
    government, _, _ = split_versions(stream(path))
    arts = articles(government)
    a1 = arts[1]
    p2, p3 = paragraph(a1, 2), paragraph(a1, 3)
    revenue, spending = rows_between(a1, 0, p2), rows_between(a1, p2, p3)
    balance = value_of(rows_between(a1, p3, paragraph(a1, 4)), 'V.', 'БЮДЖЕТНО САЛДО')
    units = {}
    for n, items in arts.items():
        if n < 2 or not re.match(r'^Чл\. \d+\. \(1\) Приема бюджета на ', items[0]['text']):
            continue
        unit, para1, _, rows = unit_budget(items, year)
        total, areas = value_of(para1, 'II.', 'РАЗХОДИ'), area_rows(n, rows)
        check_unit(n, unit, total, areas)
        units[n] = {'name': unit, 'total': total, 'areas': {label: a for no, label, a in areas if re.fullmatch(r'\d+\.', no)}}
    article = next(n for n, items in arts.items() if re.search(r'бюджетни(те)? взаимоотношения между централния бюджет и бюджетите на общините за \d{4} г\.', items[0]['text']))
    text = text_of(arts[article])
    municipal = {}
    for name, words in MUNICIPAL:
        m = re.search(words + r'\s+([\d ]+,\d)\s*хил', text)
        municipal[name] = amount(m.group(1)) if m else 0.0
    line = lambda no, label: value_of(spending, no, label)
    return {
        'revenue': value_of(revenue, 'I.', 'ПРИХОДИ'),
        'spending': line('II.', 'РАЗХОДИ'),
        'municipalities': transfer_to_municipalities(spending),
        'transfers': line('III.', 'БЮДЖЕТНИ ВЗАИМООТНОШЕНИЯ'),
        'eu': line('IV.', 'ВНОСКА'),
        'balance': balance,
        'units': units,
        'municipal': municipal,
        'municipal_article': article,
    }


def transfer_to_municipalities(rows):
    found = [amount(r[-1]) for r in rows if len(r) == 3 and r[1] == 'Общините']
    if len(found) != 1:
        raise ValueError(f'art. 1(2) "Общините": {len(found)} rows')
    return found[0]


def main():
    bill_path, act_path, year, target = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    bill, act = read(bill_path, year), read(act_path, year)
    rows = []

    def add(scope, article, name, before, after, kfp=('', '')):
        if r1(before) != r1(after):
            rows.append([scope, article, name, f'{before:.1f}', f'{after:.1f}', f'{after - before:.1f}', *kfp])

    add('revenue', '1(1)', 'Приходи, помощи и дарения', bill['revenue'], act['revenue'])
    if bill['units'].keys() != act['units'].keys():
        raise ValueError('the bill and the act list different units')
    used = set()
    for n, unit in act['units'].items():
        before = bill['units'][n]
        if before['areas'].keys() != unit['areas'].keys():
            raise ValueError(f'art. {n} {unit["name"]}: different areas')
        for area, after in unit['areas'].items():
            if r1(before['areas'][area]) != r1(after):
                if (n, area) not in KFP:
                    raise ValueError(f'art. {n} {area} changed: add its КФП box to KFP (blank if it is not certain)')
                used.add((n, area))
                add('unit', f'{n}(2)', f'{unit["name"]}: {area}', before['areas'][area], after, KFP[(n, area)])
    if used != KFP.keys():
        raise ValueError(f'KFP lists areas that did not change: {KFP.keys() - used}')
    central = [v['spending'] - sum(u['total'] for u in v['units'].values()) for v in (bill, act)]
    add('central', '1(2)', 'Собствени разходи на централния бюджет (раздел II без първостепенните разпоредители)', *central)
    for name in act['municipal']:
        add('municipal', str(act['municipal_article']), name, bill['municipal'][name], act['municipal'][name])

    change = lambda key: act[key] - bill[key]
    municipal = sum(act['municipal'].values()) - sum(bill['municipal'].values())
    for v in (bill, act):
        if r1(sum(v['municipal'].values())) != r1(v['municipalities']):
            raise ValueError(f'the municipal transfers add up to {sum(v["municipal"].values()):,.1f}, art. 1(2) "Общините" {v["municipalities"]:,.1f}')
    if r1(change('balance')) or r1(change('eu')) or r1(change('transfers')) != r1(municipal):
        raise ValueError('art. 1: the balance, the EU contribution or the transfers other than the municipalities\' changed')
    spending = sum(float(r[5]) for r in rows if r[0] in ('unit', 'central'))
    if r1(spending) != r1(change('spending')) or r1(spending + municipal) != r1(change('revenue')):
        raise ValueError(f'spending {spending:,.1f} + municipalities {municipal:,.1f} ≠ revenue {change("revenue"):,.1f}')

    with open(target, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(COLUMNS)
        w.writerows(rows)
    print(f'{len(rows)} changes: revenue {change("revenue"):+,.1f} = state budget spending {change("spending"):+,.1f} + transfers to municipalities {municipal:+,.1f} '
          f'thousand EUR; the balance ({act["balance"]:,.1f}) is unchanged')
    print(f'  → {target}')


if __name__ == '__main__':
    main()
