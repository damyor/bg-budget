import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { readCsv } from '../../../scripts/lib/csv.ts'
import { amendPlan, readAmendments, readKfpPlan, readKfpTotals, type Amendment } from '../../../scripts/lib/kfp.ts'
import type { BudgetNode, Dataset, ListFile } from '../types'

// "Budget 2027" is the КФП table of the government's bill plus the changes Parliament made (scripts/lib/kfp.ts,
// amendPlan), with the budgets of the health insurance fund and of social security from their own acts.

const root = new URL('../../../', import.meta.url)
const sources = new URL('data/sources/', root)
const load = (id: string) => JSON.parse(readFileSync(new URL(`public/data/${id}.json`, root), 'utf8')) as Dataset
const nodes = (dataset: Dataset) => {
  const map = new Map<string, BudgetNode>()
  const walk = (n: BudgetNode) => {
    map.set(n.id, n)
    n.children?.forEach(walk)
  }
  walk(dataset.root)
  return map
}
const M = 1_000_000

const plan = readKfpPlan(new URL('budget-2027/kfp-2027-by-function.csv', sources), '2027_bill_mEUR', 'mEUR')
const totals = readKfpTotals(new URL('kfp/kfp-totals.csv', sources), 'budget-2027')
const changes = readAmendments(new URL('budget-2027/parliament-amendments-2027.csv', sources))
const budget = nodes(load('budget-2027'))
const value = (id: string) => budget.get(id)!.value

describe('Parliament’s changes to the 2027 bill', () => {
  const amended = amendPlan(plan, totals, changes)

  it('leave the balance as it was: spending grows by as much as revenue', () => {
    const revenue = changes.filter((c) => c.scope === 'revenue').reduce((s, c) => s + c.change, 0)
    expect(revenue).toBeCloseTo(114 * M, 0)
    expect(amended.totals.expenditure - totals.expenditure).toBeCloseTo(revenue, 0)
    expect(amended.totals.totalWithEu - totals.totalWithEu).toBeCloseTo(revenue, 0)
  })

  it('go to their box where the act says what the money is for, and to a box of their own where it does not', () => {
    expect(amended.kfp.sub('culture', 'религиозно дело') - plan.sub('culture', 'религиозно дело')).toBeCloseTo(13_934_900, 0)
    expect(amended.kfp.fn('culture') - plan.fn('culture')).toBeCloseTo(13_934_900, 0)
    expect(amended.kfp.fn('education')).toBe(plan.fn('education'))
    expect(amended.unplaced).toBeCloseTo(100_065_100, 0)
    expect(value('g-amendments')).toBe(100_065_100)
    expect(value('c-religion')).toBe(Math.round(amended.kfp.sub('culture', 'религиозно дело')))
    expect(value('root')).toBe(Math.round(amended.totals.totalWithEu))
  })

  it('are described with the amounts of the extract', () => {
    const { note } = budget.get('g-amendments')!
    const by = (start: string) => changes.find((c) => c.item.startsWith(start))!.change / M
    const municipal = changes.filter((c) => c.scope === 'municipal').reduce((s, c) => s + c.change, 0) / M
    const amounts = [municipal, by('Трансфери за други целеви'), by('Обща изравнителна'), by('Целева субсидия'), by('Трансфер за зимно'), -by('Собствени разходи')]
    for (const v of amounts) {
      expect(note!.bg).toContain(`${v.toFixed(1).replace('.', ',')} млн. €`)
      expect(note!.en).toContain(`€${v.toFixed(1)} m`)
    }
  })

  it('refuse a box that the table does not have', () => {
    const wrong: Amendment = { ...changes[1], fn: 'Няма такава функция' }
    expect(() => amendPlan(plan, totals, [wrong])).toThrow(/unknown КФП function/)
    expect(() => amendPlan(plan, totals, [{ ...changes[1], sub: 'няма такава подфункция' }])).toThrow(/missing/)
  })
})

describe('the 2027 fund acts in "Budget 2027"', () => {
  const act = (file: string) => {
    const rows = readCsv(new URL(`budget-2027/${file}`, sources))
    return (test: (r: Record<string, string>) => boolean) => Math.round(Number(rows.find(test)!.value_kEUR) * 1000)
  }

  it('itemise the health insurance fund to the euro', () => {
    const row = act('nhif-2027-tables.csv')
    const line = (no: string) => row((r) => r.table_idx === '2' && r.row_no === no)
    expect(value('h-nhif')).toBe(5_683_586_800)
    expect(budget.get('h-nhif')!.children!.reduce((s, c) => s + c.value, 0)).toBe(value('h-nhif'))
    expect(value('h-nhif-hospital')).toBe(line('1.1.3.7.'))
    // Paid by the fund itself from 2027: lines of their own, no longer under the ministry's transfer.
    expect(value('h-nhif-children')).toBe(line('1.1.3.8.2.'))
    expect(value('h-nhif-aids')).toBe(line('1.1.3.6.2.'))
    expect(value('h-nhif-devices') + value('h-nhif-aids')).toBe(line('1.1.3.6.'))
    expect(value('h-nhif-abroad') + value('h-nhif-children')).toBe(line('1.1.3.8.'))
    expect(value('h-nhif-moh')).toBe(32_742_800)
    expect(budget.has('h-nhif-moh-aids')).toBe(false)
  })

  it('split all the pensions by fund', () => {
    const pensions = budget.get('s-pensions')!
    expect(pensions.children!.map((c) => c.id).sort()).toEqual(['s-pen-accident', 's-pen-art69', 's-pen-labour', 's-pen-noncontrib', 's-pen-teachers'])
    // The act's own total of the ДОО pensions plus the Teachers' Pension Fund.
    expect(pensions.children!.reduce((s, c) => s + c.value, 0)).toBe(14_669_530_100 + 87_133_200)
    expect(Math.abs(pensions.value - (14_669_530_100 + 87_133_200))).toBeLessThan(0.1 * M)
  })

  it('split the cash benefits by type', () => {
    expect(value('s-ben-noi')).toBe(1_744_864_000)
    expect(value('s-ben-sickness')).toBe(767_700_000)
    expect(value('s-ben-childcare')).toBe(178_000_000)
    expect(value('s-svc-noi')).toBe(109_141_700)
  })
})

describe('the cost standards of 2027', () => {
  const list = JSON.parse(readFileSync(new URL('public/data/lists/education-standards-2027.json', root), 'utf8')) as ListFile
  const column = Object.fromEntries(list.columns.map((c, i) => [c.id, i]))
  const rows = list.rows!
  const row = (section: string, measure: string) => rows.find((r) => r[column.section] === section && r[column.measure] === measure)!

  it('are the 75 of the decision, with the amounts for a general school', () => {
    expect(rows.length).toBe(75)
    expect(row('2', 'брой институции')[column.euro]).toBe(47_300)
    expect(row('2', 'брой паралелки')[column.euro]).toBe(10_039)
    expect(row('2', 'брой ученици')[column.euro]).toBe(1_976)
  })

  it('stand next to the same standard of 2026, also where its section or name changed', () => {
    expect(row('2', 'брой институции')[column.before]).toBe(44_500)
    // Section 27 was 26 in 2026; the half-day preparatory groups have a new name.
    expect(row('27', 'брой деца')[column.before]).not.toBeNull()
    expect(rows.find((r) => String(r[column.standard]).startsWith('Стандарт за полудневна група'))![column.before]).toBe(2_286)
    // New (individual education, special needs) or merged (scholarships).
    expect(rows.filter((r) => r[column.before] === null).map((r) => r[column.section])).toEqual(['15', '20'])
  })

  it('stay below the act’s money for education in the municipalities', () => {
    const covered = rows.reduce((sum, r) => sum + ((r[column.amount] as number | null) ?? 0), 0)
    expect(covered / value('ed-municipal')).toBeGreaterThan(0.94)
    expect(covered).toBeLessThan(value('ed-municipal'))
  })
})
