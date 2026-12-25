# 2027 budget sources

CSV extracts of the adopted 2027 budget: the State Budget Act, the budget acts of the health insurance fund (НЗОК) and
of state social security (ДОО), and the medium-term budget forecast 2027–2029 that came with the bill. Amounts are in
thousand euro (`kEUR`, or `amount_thousand_EUR`) or, in the forecast's КФП tables, million euro (`mEUR`), as printed.
`scripts/ministries.ts`, `scripts/municipalities.ts` and `scripts/budgetPlan.ts` (called from `scripts/build-data.ts`)
turn them into "Ministries 2027", "Municipalities 2027" and "Budget 2027" (by purpose). Everything was retrieved on
25.12.2026; the raw files and their addresses are in `data/cache/{zdb,nhif,doo,bill}-2027/MANIFEST.md`.

| Document | Where |
| --- | --- |
| Закон за държавния бюджет на Република България за 2027 г., adopted 11.12.2026, ДВ бр. 115 от 22.12.2026 („the act“) | https://dv.parliament.bg/DVWeb/showMaterialDV.jsp?idMat=248496 |
| Закон за бюджета на НЗОК за 2027 г., adopted 9.12.2026, the same issue | https://dv.parliament.bg/DVWeb/showMaterialDV.jsp?idMat=248406 |
| Закон за бюджета на ДОО за 2027 г., adopted 9.12.2026, the same issue | https://dv.parliament.bg/DVWeb/showMaterialDV.jsp?idMat=248405 |
| РМС № 868/16.11.2026: the State Budget bill (attachment 1, „the bill“) and its memorandum, „Актуализирана средносрочна бюджетна прогноза за периода 2027–2029 г.“ (attachment 2, „the forecast“) | https://strategy.bg/bg/pris/legal-information/reseniia/171496 (files https://strategy.bg/download/1330254 and /1330255) |
| РМС № 870/16.11.2026: the ДОО bill and its memorandum (attachment 2) | https://strategy.bg/bg/pris/legal-information/reseniia/171498 |
| The bill in Parliament, no. 52-602-01-71, with every unit's budget by programme | https://www.parliament.bg/bills/52/52-602-01-71.zip |

**Not published yet** (checked 25.12.2026 on strategy.bg, up to ПМС № 378 and РМС № 1002 of 23.12.2026): the decree on
implementing the 2027 budget (2026: ПМС № 102, with the final programme budgets) and a forecast aligned with the act
(2026: РМС № 597, with the КФП by function). When they are, `amendPlan` below and the bill's programme budgets go.

| File | Content | Source |
| --- | --- | --- |
| `state-budget-2027-spending-units.csv` | Expenditure of the 47 first-level spending units by policy / functional area (para. 2 of each unit's article), 161 rows | Act, art. 2–48, ал. 2 |
| `municipal-transfers-2027.csv` | The central budget's transfers to each of the 265 municipalities by type, with the act's "ВСИЧКО:" rows | Act, art. 52 |
| `municipal-delegated-2027.csv` | The general subsidy for state-delegated activities of each municipality, by function | Act, art. 53 |
| `state-budget-2027-university-transfers.csv` | The Ministry of Education's transfers to the Academy of Sciences and the 33 state universities (art. 16(4)) and the Ministry of Defence's to the 4 military schools (art. 11(4)) | Act, art. 16, ал. 4 and art. 11, ал. 4 |
| `parliament-amendments-2027.csv` | Every amount that differs between the bill and the act, with its КФП box where that is certain | Bill and act |
| `nhif-2027-tables.csv` | The health insurance fund's budget, art. 1 (revenue and expenditure tables) | НЗОК act |
| `social-security-2027-tables.csv` | State social security by fund, the Teachers' Pension Fund (annex 4) and the consolidated budget | ДОО act, art. 1–8, annexes 4 and 5 |
| `social-security-2027-benefits.csv` | Cash benefits by type (sick pay, maternity, childcare, unemployment …), million euro | Memorandum to the ДОО bill |
| `kfp-2027-by-function.csv` | КФП expenditure by function and sub-function, with the reserve distributed, without the EU contribution: 2026 expected, 2027 bill, 2028–2029 forecast, million EUR and % of GDP | Forecast, Table III-1 |
| `kfp-main-indicators.csv`, `kfp-national-budget.csv` | КФП main indicators (revenue, expenditure, interest, EU contribution, balance) and the national budget's, 2025 report – 2029 forecast, million EUR and % of GDP | Forecast, Tables II-1 and II-2 |
| `expenditure-ceilings-2027-2029.csv` | Expenditure ceilings of the 49 budget organisations (45 state-budget units, the National Social Security Institute with its pensions, two smaller funds and the NHIF), 2027–2029, thousand EUR | Forecast, annex 4 |
| `transfers-universities-media.csv` | Transfers to public media, the Academy of Sciences, the state universities and the military schools, 2027–2029, thousand EUR (the layout of the 2026 file) | Forecast, annex 6 |
| `state-budget-2027-programmes.csv`, `state-budget-2027-programme-lines.csv` | The budgets of 43 units by programme and by line (section "Programme budgets") | The programme budgets that came with the bill |
| `mtbf-2027-2029-fses.parts.csv`, `mtbf-2027-2029-sfa-eu.parts.csv`, `mtbf-2027-2029-entities.parts.csv` (+ `.json`) | Drill-down parts: ФСЕС, State Fund Agriculture's EU account, ПУДООС, the Agricultural Academy and two state enterprises (sections "Energy" and "Annexes 7 and 8" below) | Forecast, annexes 7 and 8 |

Column formats are those of the 2026 files (see `../budget-2026/README.md`). Article numbers differ from 2026: the
units are art. 2–48 (2026: 2–47; the Anti-Corruption Commission, a unit in 2024–2025 but not in 2026, is art. 32
again), the municipal transfers art. 52 (2026: 51) and the delegated activities art. 53 (2026: 52); the university
paragraphs keep their 2026 numbers.

## From the bill to the act

Parliament changed little of the money. `parliament-amendments-2027.csv` (`scripts/extract/budget_amendments.py`) has every
amount of art. 1, art. 2–48 (ал. 2) and art. 52 that differs, thousand EUR:

| `scope` | What | Bill | Act | Change |
| --- | --- | ---: | ---: | ---: |
| `revenue` | Art. 1(1) I. revenue, grants and donations (art. 115: at least 114 m from the Bulgarian Development Bank) | 30 949 719,3 | 31 063 719,3 | +114 000,0 |
| `unit` | Council of Ministers, religion policy (§ 16: the subsidy per believer 7.7 → 10.2 euro) | 36 744,2 | 50 679,1 | +13 934,9 |
| `central` | The central budget's own spending (art. 1(2) II. less the units): other current −7 945,8, capital −1 989,1 | 3 762 276,7 | 3 752 341,8 | −9 934,9 |
| `municipal` | Equalising subsidy | 255 658,0 | 295 658,0 | +40 000,0 |
| `municipal` | Winter maintenance of roads | 25 100,0 | 30 100,0 | +5 000,0 |
| `municipal` | Capital spending | 255 000,0 | 274 500,0 | +19 500,0 |
| `municipal` | Other targeted spending on local activities (new column 7) | — | 45 500,0 | +45 500,0 |

Spending and transfers grow by as much as revenue (+114 000,0), so the balance stays −5 410 275,9; the script stops if
that is not so. The act on state social security was adopted with the bill's amounts. In the health insurance fund's the
total is the bill's, but 10 200,0 moved from medicines for home treatment (row 1.1.3.5) to general practitioners (+3 500,0)
and medical laboratories (+6 700,0).

**In "Budget 2027".** The КФП by function exists only for the bill, so the dataset is that table plus these changes
(`amendPlan` in `scripts/lib/kfp.ts`): religion goes to its sub-function; the other +100 065,1 thousand EUR, whose
function neither text gives, is one box of its own, `g-amendments` „Добавено от парламента, още неразпределено по
области“, under „Държавно управление, дълг и ЕС“. The totals after the changes are this arithmetic, not published
figures: expenditure 54 579,3, with the EU contribution **56 086,1**, revenue 51 179,2, balance −4 907,0 million EUR.

The draft of 6.11.2026 that the site showed until December (public consultation on minfin.bg) differs from the bill of
16.11.2026 by the government's own changes: the culture ministry +21 300,0, the transport ministry +51 746,4 and the
National Protection Service −520,0 thousand EUR, taken from the central budget's own spending; art. 1 is the same.

## Spending units (art. 2–48)

`state-budget-2027-spending-units.csv` — `article`, `spending_unit` (genitive, as in "Приема бюджета на …"),
`breakdown_type` (`functional_area` or `policy_or_program`, from the paragraph's wording), `row_no`,
`policy_area_or_program` (as printed), `amount_thousand_EUR`. Rows without a number are "в т.ч." lines and the
"Всичко:" total. The 2026 file's stray column-number rows ("1, 2") are not repeated.

Checks (the extractor stops on any failure; `scripts/ministries.ts` checks the totals again):

- Every unit's top-level areas add up to its "Всичко:" row, which equals the unit's expenditure in para. 1 (row
  II. РАЗХОДИ); every split area ("7.1.", "7.2.") equals the sum of its parts.
- Art. 1(2) row 5.2 (reserve of the judiciary, 460,0) and row 5.3 (of the National Assembly, 255,6) equal the units' own
  reserves.
- All 47 units together (14 481 454,3; 2026: 46 units, 13 326 470,3) are below art. 1(2) II. РАЗХОДИ (18 233 796,1); the
  rest, 3 752 341,8, is the central budget's own expenditure — interest (1 396 089,2), the disaster reserve (66 467,9)
  and the rest, which the act does not itemise (2026: 4 274 103,8).
- The site keeps the 2026 ids. The only new unit, the Anti-Corruption Commission, has its 2024–2025 id.

The judiciary's 752 184,0 is the government's version. The Supreme Judicial Council had asked for 868 105,3 (its own
draft, printed next to the government's in the draft of 6.11.2026 and in the bill's package). Art. 2(3) gives the 752 184,0
by body: Висш съдебен съвет 47 000,0; Върховен касационен съд 20 374,0; Върховен административен съд 24 073,0; Прокуратура
267 596,0; Съдилища 380 570,0; Национален институт на правосъдието 3 618,0; Инспекторат 8 493,0; reserve 460,0.

## Transfers to municipalities (art. 52) and delegated activities (art. 53)

`municipal-transfers-2027.csv` — as for 2026: `province`, `municipality`, `ebk_code`, `transfer`, `column`,
`amount_kEUR`, and the act's "ВСИЧКО:" rows at the end.

| Type | Column | 2027 act, thousand EUR | 2026 act |
| --- | --- | --- | --- |
| Обща субсидия за делегираните от държавата дейности | 3 | 4 626 381,3 | 4 351 706,0 |
| Обща изравнителна субсидия | 4 | 295 658,0 | 255 658,0 |
| Трансфер за зимно поддържане и снегопочистване на общинските пътища | 5 | 30 100,0 | 25 100,0 |
| Целева субсидия за капиталови разходи | 6 | 274 500,0 | 255 000,0 |
| Трансфери за други целеви разходи за местни дейности (the minimum wage) | 7 | 45 500,0 | 40 500,0 |
| **All transfers to municipalities** = art. 1(2), row III.1.1 „Общините“ | | **5 272 139,3** | **4 927 964,0** |

`municipal-delegated-2027.csv` — the 2026 columns: `oblast`, `municipality`, `total_delegated(1=2+3+4+5+6+7+8)`,
`municipal_administration(2)`, `of_which_mayors(2a)`, `of_which_admin_staff(2b)`, `defence_security(3)`,
`education(4)`, `health(5)`, `social_services(6)`, `culture(7)`, `economic_activities(8)`; the "ВСИЧКО:" row last
(4 626 381,3; education 3 103 944,8; municipal administration 441 447,9). It was read from the draft's PDF and equals
the act's table in every cell.

Checks (`scripts/extract/municipal_transfers.py` stops on any failure; `scripts/municipalities.ts` checks the totals
again): 265 municipalities, the same as in the 2024–2026 acts; on every row column 2 = 3 + 4 + 5 + 6 + 7; every column adds
up to the "ВСИЧКО:" row and to the text of art. 52; the grand total equals art. 1(2) row III.1.1; in art. 53 every row
and column adds up, and each municipality's total equals its delegated-activities subsidy in art. 52.

Amounts per resident on the site use the population on 31 December 2025 (NSI), the latest available. The uniform cost
standards behind the education money (РМС № 873/16.11.2026) are in `../cities/standards-2027-education.csv`.

## Universities (art. 16(4) and 11(4))

`state-budget-2027-university-transfers.csv` — the 2026 columns. The 38 institutions are the same as in 2026, with the
same names, so they keep the 2026 `id`, `short_bg` and `name_en`. Both lists add up to their printed "Всичко:"
totals: Ministry of Education 843 054,1 (Academy of Sciences 140 323,5; 33 universities 702 730,6; 2026: 792 877,6)
and Ministry of Defence 46 953,5 (2026: 45 836,8). Spot-checks: Софийски университет 115 855,7; Технически
университет – София 83 714,1; Национален военен университет 20 318,4. As in 2026, these transfers are not part of the
ministries' expenditure; on the site they are a note on each ministry.

## Health insurance fund and social security

`nhif-2027-tables.csv`, `social-security-2027-tables.csv` — `table_idx`, `article`, `paragraph`, `caption`, `row_no` (the
act's row numbers, which `scripts/budgetPlan.ts` looks up), `label`, `value_kEUR`. `social-security-2027-benefits.csv` —
`item`, `value_mEUR`, `source`. Made by `scripts/extract/fund_acts.py`, which checks every caption's total and every row with
numbered parts.

- **НЗОК: 5 683 586,8** thousand EUR (2026: 5 256 677,2), the same as its ceiling in the forecast's annex 4. Two lines are new
  against 2026: from 2027 the fund itself pays for the treatment of children (row 1.1.3.8.2, 44 758,1) and for the aids and
  devices of people with disabilities (row 1.1.3.6.2, 26 121,1), which in 2024–2026 it paid with the Ministry of
  Health's transfer. On the site they are `h-nhif-children` and `h-nhif-aids`; `h-nhif-moh`, what is still paid with that
  transfer, is smaller by them.
- **ДОО: 16 527 469,0** thousand EUR; pensions 14 669 530,1 and, with the Teachers' Pension Fund, 87 133,2 more:
  14 756,7 million EUR, exactly the КФП sub-function „пенсии“. Benefits 1 744 864,0; the memorandum's nine types add up
  to 1 744,7 million EUR. The Institute's own administration (109 141,7) is `s-svc-noi`, as in 2026.

## By purpose: the forecast 2027–2029

`kfp-2027-by-function.csv` — the layout of `../budget-2026/kfp-2026-by-function.csv`: `level` (`function` /
`subfunction`), `function`, `subfunction` (as printed, without the leading "-"), `2026_expected_mEUR` (the table's
"2026 Очаквано"), `2027_bill_mEUR` ("2027 Проект"), `2028_forecast_mEUR`, `2029_forecast_mEUR`, and the printed
`<year>_pctGDP`. The 9 functions and 23 sub-functions have exactly the names of the 2026–2028 forecast, so they get the
same node ids (`scripts/lib/kfp.ts`). The 2026 column is the ministry's expectation for 2026, not the programme: it
differs from the 2026 programme by 0.1–0.3 m in four sub-functions and is not used.

`kfp-main-indicators.csv`, `kfp-national-budget.csv` — `indicator` (as printed; a "% от БВП" row is named after the
row above it), `unit` (`mEUR` or `pctGDP`), then `2025_report`, `2026_expected`, `2027_bill`, `2028_forecast`,
`2029_forecast`. `transfers-universities-media.csv` — as the 2026 file, with the columns 2027 г., 2028 г., 2029 г.

| КФП 2027, million EUR | The bill's forecast | With Parliament's changes |
| --- | ---: | ---: |
| Revenue, grants and donations | 51 065,2 (36,1% of GDP) | 51 179,2 |
| Expenditure | 54 465,3 (interest 1 425,6) | 54 579,3 |
| Contribution to the EU budget | 1 506,8 | 1 506,8 |
| **Expenditure and EU contribution** (the site's total) | **55 972,1** (39,6% of GDP; `../kfp/kfp-totals.csv`) | **56 086,1** |
| Balance (cash) | −4 907,0 (−3,5% of GDP) | −4 907,0 |
| GDP (Table I-2) | 141 302 | |

Checks (`scripts/extract/kfp_forecast.py` stops on any failure; the build checks the trees again):

- Every function's sub-functions add up to it (all four columns; at most 0.1 m per sub-function of rounding).
- The 9 functions add up to Table II-1 "Разходи" in every column (within the rounding the forecast's own footnote warns
  of); "Р-ди некласифицирани" equals the interest in every column. In Tables II-1 and II-2 expenditure + EU contribution
  = the total, and non-interest expenditure + interest = expenditure.
- Annex 4's ceilings for the 45 state-budget organisations equal the units' expenditure in the bill. Annex 6 is the
  bill's art. 16(4) and 11(4), which the act has unchanged.
- All tables of the forecast of 16.11 were compared with those of the first version (6.11.2026): only the ceilings of
  the units named above differ.

## How the files were made

```sh
C=data/cache; O=data/sources/budget-2027
python3 -P scripts/extract/spending_units.py $C/zdb-2027/zdb-2027.html 2027 $O/state-budget-2027-spending-units.csv
python3 -P scripts/extract/municipal_transfers.py   # all years
python3 -P scripts/extract/university_transfers.py $C/zdb-2027/zdb-2027.html \
    $O/state-budget-2027-university-transfers.csv data/sources/budget-2026/state-budget-2026-university-transfers.csv
python3 -P scripts/extract/budget_amendments.py $C/bill-2027/26RH868pr.1.docx $C/zdb-2027/zdb-2027.html 2027 \
    $O/parliament-amendments-2027.csv
python3 -P scripts/extract/kfp_forecast.py $C/bill-2027/26RH868pr.2.docx $C/bill-2027/26RH868pr.1.docx $O
python3 -P scripts/extract/fund_acts.py nhif $C/nhif-2027/nhif-2027.html 2027 $O/nhif-2027-tables.csv
python3 -P scripts/extract/fund_acts.py social $C/doo-2027/doo-2027.html 2027 $O/social-security-2027-tables.csv
python3 -P scripts/extract/fund_acts.py benefits $C/doo-2027/26RH870pr.2.docx 2027 $O/social-security-2027-benefits.csv
```

`scripts/extract/zdb_pdf.py` reads an act or bill as a stream of text and tables from the Gazette's HTML, a `.docx` or a
PDF. `-P` keeps the user site-packages, where python-docx and pdfplumber are installed.

## Energy: the Electricity System Security Fund (drill-down part)

**`mtbf-2027-2029-fses.parts.csv`** (+ `.json`) splits „Енергетика, горива и минно дело“ (`e-energy`,
€1,422.6 m) into the Electricity System Security Fund (`e-energy.fses`, **€1,356,342,900**) and a remainder
(`e-energy.rest`, €66,257,100). Source: the forecast (above), приложение № 8 „Размери на
разходите и трансферите (нето) по други икономически обособени лица и структурни единици, включени в КФП за периода
2027–2029 г.“, row 2, column 2.1 „Разходи“, thousand EUR (1 356 342,9). The fund has no net transfers in 2027–2029
(column 2.2 is empty and column 2 equals 2.1: 1 356 342,9; 1 076 282,9; 1 076 282,9).

Basis `mapped`, with the same mapping as the 2026 part (`../budget-2026/README.md`, "Energy"): in the 2024 and 2025
reports all the fund's КФП spending is in this sub-function. Cross-check: the fund is 95.3% of the box (in the
actuals 95.8% and 91.1%); the previous forecast (РМС № 597/2026, annex 8) had 1 285 995,9 thousand EUR of
expenditure for the fund in 2027. The Ministry of Energy's area „Енергетика“ (€36.8 m) is grafted beside the fund
with its programmes ("In the boxes by purpose" below), and the remainder is €29.5 m.

## Annexes 7 and 8: State Fund Agriculture's EU account and the other КФП entities (drill-down parts, 14.11.2026)

The same reading as for 2026 (`../budget-2026/README.md`, "Annexes 7 and 8": why each entity belongs to its box,
the 2024 and 2025 report columns, no double counting), from the forecast (above): приложение № 7 and приложение № 8,
column 2.1 „Разходи“, thousand EUR ×1000, basis `mapped`.

| Part | Box | 2.1 „Разходи“, € | Remainder after, € m |
| --- | --- | ---: | ---: |
| `e-agriculture.sfa-eu` Сметка за средствата от ЕС на Държавния фонд „Земеделие“ (`mtbf-2027-2029-sfa-eu.parts.csv`) | `e-agriculture` | 615,744,300 | `e-agriculture.rest` 982.9 → 367.1 |
| `c-environment.pudoos` ПУДООС (`mtbf-2027-2029-entities.parts.csv`: this row and those below) | `c-environment` | 47,753,400 | `c-environment.rest` 945.2 → 897.4 |
| `g-science.ssa` Селскостопанска академия | `g-science` | 55,483,200 | `g-science-other` 360.6 → 303.4 |
| `g-science.dpnpc` ДП „Научно-производствен център“ | `g-science` | 1,677,300 | (same) |
| `e-other.dpusya` ДП „Управление и стопанисване на язовири“ | `e-other` (a leaf until now) | 8,672,200 | `e-other.rest` 1,312.2 (new) |

- *Checked against the document* (columns 2 / 2.1 / 2.2): State Fund Agriculture's account 199 036,4 / 615 744,3 /
  416 707,9 (2.2 equals the act's art. 1(2), section III, item 1.5, 416 707,9); ПУДООС 29 896,2 / 47 753,4 /
  17 857,2; Селскостопанска академия 9 203,3 / 55 483,2 / 46 279,9; ДП НПЦ 1 677,3 / 1 677,3 / —; ДП УСЯ — /
  8 672,2 / 8 672,2 (the two figures sit under 2.1 and 2.2 by their position on the page, as in 2026). Each
  column 2 equals 2.1 − 2.2.
- *Cross-check.* The forecast's text (pp. 141–142) gives State Fund Agriculture's EU-funded expenditure and payments
  as up to €1,629.8 m in 2027 (direct payments €850.5 m, market measures €95.6 m, rural development €846.5 m;
  Table V-1 €1,604.3 m), more than the account's КФП expenditure; the 2025 actual's EU funds in the sub-function were
  €859.9 m. The previous forecast had 728 987,2 thousand EUR for the account in 2027 and 44 446,9 for ПУДООС.
- *„Други дейности по икономиката“* (€1,320.9 m; 2025 actual €410.5 m) is one line of Table III-1 (p. 73) here
  too; the remainder keeps the leads (ledger `e-other.rest`, budget-2027).
- *Size*: `budget-2027.json` grew from 396.7 KB (61.8 KB gzipped) to 403.1 KB (63.1 KB gzipped).

## Programme budgets (from the bill)

The government's decree with the final programme budgets (as ПМС № 102/2026 for 2026) is not published yet. The bill
came with every unit's „Проектобюджет за 2027 г. и актуализирана бюджетна прогноза за 2028–2029 г. в програмен
формат“, one PDF per unit, and those are used here:

- Document: State Budget bill 2027, № 52-602-01-71, <https://www.parliament.bg/bg/bills/ID/167645>; the files are in
  <https://www.parliament.bg/bills/52/52-602-01-71.zip>. Retrieved 25.12.2026. Thousand euro in the PDFs.
- `state-budget-2027-programmes.csv` — 43 units, 97 policy / functional areas, 182 programmes inside them (another 17
  stand at area level); columns as in 2026 (`../budget-2026/README.md`), `amount_EUR` in whole euro.
- `state-budget-2027-programme-lines.csv` — 745 lines: staff, running costs, capital and the named administered items.
  `derived` is empty for printed amounts, `remainder` (an item minus its „в т.ч.“ parts), `unsplit` or `voted` (below).
- Only „По бюджета на ПРБ“ (the unit's own budget) is taken, not „По други бюджети и сметки за средства от ЕС“.
- Sum: **€13,610,035,500** = the act's €14,481,454,300 minus the four units without programmes: the National Assembly
  (69,657.0 thousand), the judiciary (752,184.0; the Supreme Judicial Council's own version is in the bill, not the
  act's), ДА „Разузнаване“ (33,831.8) and the Financial Supervision Commission (15,746.0). These stay by area.

What the extractor (`scripts/extract/programme_budgets_bill.py`) checks, stopping on any difference: lines = I.1 and
items = II. of every programme; I.1 + II. = „Общо разходи по бюджета“; the same three amounts stand in the unit's
summary table for 2027; programmes = area = the act (`state-budget-2027-spending-units.csv`), areas = unit = the act.
All 43 units agree after the corrections below. In the transport ministry's summary table the last amount wraps over
two lines, so for 2300.01.01, 2300.01.02 and 2300.02.01 the administered amount there was read by eye.

**What Parliament changed.** One unit's area differs from the bill: 0300.04.01 „Вероизповедания“ is 36,744.2 in the
bill and 50,679.1 in the act. The increase, 13,934.9, is a line of its own („Увеличение от Народното събрание“,
`voted`); art. 1 (2) shows it as subsidies to non-profit legal entities, and § 16 sets the subsidy at €10.2 per
believer, but the act does not say how it is divided.

**Corrections of misprints** (thousand euro; each confirmed by two other printed totals; the extractor applies one
only if it finds the misprinted value):

| Programme | Printed | Used | Why |
| --- | --- | --- | --- |
| 7400.01.01 Innovation, I.1 | 9 351,6 | 11 768,4 | its three lines, the programme total 16 406,2 and the summary table |
| 1600.02.01 Hospital quality, II. | 11 060,2 | 41 060,2 | its items (41 052,0 + 8,2), the total 63 254,0 and the summary table |
| 1800.02.04 Festivals, running costs in I.1 | 445,2 | 2 445,2 | block I, I.1 itself and the summary table |
| 3300.01.01 Files commission, total | 0,0 | 2 468,3 | I.1 and the act |
| 8300.01.01 Auditors' oversight, total | 1489,97 | 1 489,9 | I, I.1, the summary table and the act |
| 8600.01.01 Data centre agency, I.1 and total | 71 196,6 | 71 196,9 | its three lines and the act: 0,3 of rounding |
| 1200.01.04 Military medicine, the only item of II. = 0,6 | blank | 0,6 | II. and the total |
| 2200.04.00 Agriculture, administration: technical assistance for Mongolia, 323,0 | under II. = 0,0 | left out | I.1 = total = summary table = act without it |

The 0,3 of 8600.01.01 is the only rounding difference.

**A gap inside a document.** 1800.02.03 „Сценични изкуства“: I.1 is 157 096,8 (also in the summary table and, through
the area, in the act), but staff, running costs and capital add up to 148 396,8. The missing 8 700,0 is a line of its
own, „Ведомствени разходи без разбивка“ (`line` and `derived` = `unsplit`).

**Codes.** 4600.00.00 over the nuclear regulator's table is 4600.01.01. The innovation ministry's „Администрация“ is
7400.03.00 here and 7400.00.03 (irregular) in the 2026 decree; the decree's code is kept so that the programme has one.
Its summary table prints 7500.02.01/02 for 7400.02.01/02. The culture ministry's prints the unit total as 1800.01.00.
The labour, environment, energy and innovation ministries' documents repeat the table for the whole unit after the
last programme (the environment ministry under the code 1900.04.00); these are not programmes.

**Against 2026** (same names and codes unless listed; ids: `idsBefore` in `scripts/build-data.ts`: the
ids of the years already on the site stay, as they are in shared links):

- 1600.01.01 is now „Държавен здравен контрол и промоция на здравето“: it takes in 2026's 1600.01.01 (state health
  inspection), 1600.01.02 (non-communicable diseases) and 1600.01.03 (infectious diseases). The new programme has the
  id `p1600-01-01-from-2027`, so the two are not compared.
- 8100 Commission for Counteracting Corruption is a unit again; its programme has another name than in 2024–2025
  (2027: `p8100-01-01-from-2027`). The Audit Office's corruption-prevention programme 0500.02.01 of 2026 is gone.
- 8200.01.01 (elections) and 2200.01.08 have no money in 2027.

**Names.** Where an item has the decree's amount for 2026 in its 2026 column, it is that item and takes its name (the
PDFs often print only the budget paragraph, e.g. „Субсидии на организации с нестопанска цел“); otherwise the decree's
wording is used when the two are nearly the same. Budget paragraph numbers („, § 46 00“) are dropped. Headings that
repeat the sum of the items under them („Издръжка“, „Капиталови разходи“ …) are dropped, and items without money in
2027 are left out. 2500.02.01 keeps the document's name, as the decree's is about the 2026 games. „ПК“ in an item of
1800.02.06 is not explained in the document.

**Comparing with 2026.** The 2026 decree splits the staff of 8 programmes into delegated budgets and the rest; the
PDFs do not. The culture ministry prints an administered „Издръжка“ separately in 1800.01.02, .02.03, .02.04 and
.02.06 (3,164.2 in all), which the decree has inside the named items; 744.2 for literary heritage in 2026 is three
items in 2027 (205.0 + 205.0 + 334.2).

### In the boxes by purpose

The programme map (`../../drilldown/programme-map.csv`) now follows 2026 programme by programme: 148 areas, programmes
and items, **€14,072.5 m** of the act's €14,481.5 m, go into 21 boxes (before: 79 areas, €6,914.4 m); €408.9 m is left
out for the reasons of 2026. € m:

| Box | Grafted before | Grafted now | Box's remainder before | Now |
| --- | ---: | ---: | ---: | ---: |
| `defence` | 0.0 | 2,752.6 | 2,907.2 (no parts) | 154.6 |
| `o-police` | 2,185.8 | 2,320.3 | 484.7 | 350.2 |
| `e-transport` | 623.6 | 1,722.5 | 2,618.8 | 1,519.9 |
| `s-ben-assistance` | 0.0 | 1,345.2 | 1,431.1 | 86.0 |
| `s-svc-other` | 104.8 | 986.1 | 1,598.4 | 717.0 |
| `ed-other` | 800.8 | 896.7 | 975.1 | 879.2 |
| `o-judiciary` | 752.2 | 844.2 | 118.3 | 26.3 |
| `h-other` | 702.1 | 830.8 | 315.3 | 186.6 |
| `e-agriculture` | 182.5 | 440.4 | 367.1 | 109.3 |
| `c-culture-other` | 36.7 | 261.2 | 538.5 | 314.0 |
| `c-sport` | 78.5 | 83.4 | 71.6 | 66.7 |
| `g-science-other` | 0.0 | 81.5 | 303.4 | 221.9 |
| `e-other` | 0.0 | 45.4 | 1,312.2 | 1,266.9 |
| `c-housing` | 0.0 | 14.9 | 1,177.1 (no parts) | 1,162.2 |

Unchanged: `g-executive-other` 978.0, `o-prisons` 226.6 (now two programmes), `g-services` 93.1, `c-religion` 50.7,
`c-environment` 40.7, `e-energy` 36.8, `e-tourism` 21.5.

`e-other` stays mostly unexplained: the economy ministry's programmes are €45.4 m and the state dams €8.7 m of
€1,320.9 m. The innovation ministry's document has another €740.4 m through EU and other accounts (7400.01.01 220.3,
7400.01.02 520.1), which may be here; it is a lead in the ledger, not a part. The same column exists for every unit
(transport €1,261.5 m, environment €379.5 m, labour €519.3 m …).

How the files were made (the PDFs of the ZIP unpacked into `data/cache/bill-2027/x/`; about a minute):

```sh
python3 -P scripts/extract/programme_budgets_bill.py data/cache/bill-2027/x data/sources/budget-2027/state-budget-2027
```

Hand-written `short_bg` / `name_en` are kept from an earlier run, as in 2026. Spot-checked by eye against the PDFs:
1200.01.08, 1300.01.01, 1500.02.01, 1600.01.01, 1600.02.02, 1700.01.03, 2100.02.02, 2200.01.11, 2300.01.02, 5300.01.02
and 7400.01.01 (every line).
