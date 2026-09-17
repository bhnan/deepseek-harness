/** Calendar grid and synthetic-data helper behaviors. */

import { describe, expect, it } from 'vitest'
import { buildMonthGrid, SYNTHETIC_TODAY, weekDates } from '../src/data/calendar.ts'
import { COMPOSER_PLACEHOLDERS, NAV_RANGES, NAV_SERIES_BY_RANGE, replyChunks } from '../src/data/synthetic.ts'
import type { DashboardId } from '../src/state/workbench.ts'

describe('weekDates', () => {
  it('returns the Monday-first week containing the date', () => {
    const week = weekDates(2026, 9, 16)
    expect(week.map(cell => cell.day)).toEqual([14, 15, 16, 17, 18, 19, 20])
    expect(week[2]?.isToday).toBe(true)
  })

  it('crosses month boundaries without leaving gaps', () => {
    const week = weekDates(2026, 9, 1)
    expect(week.map(cell => cell.day)).toEqual([31, 1, 2, 3, 4, 5, 6])
    expect(week[0]?.month).toBe(8)
    expect(week[1]?.inMonth).toBe(true)
    expect(week[0]?.inMonth).toBe(false)
  })
})

describe('buildMonthGrid', () => {
  it('covers September 2026 in whole Monday-first weeks', () => {
    const grid = buildMonthGrid(2026, 9)
    expect(grid[0]?.[1]?.day).toBe(1)
    expect(grid[grid.length - 1]?.[2]?.day).toBe(30)
    for (const week of grid) expect(week).toHaveLength(7)
    const days = grid.flat().filter(cell => cell.inMonth).map(cell => cell.day)
    expect(days).toEqual(Array.from({ length: 30 }, (_, index) => index + 1))
  })

  it('marks exactly the synthetic today', () => {
    const grid = buildMonthGrid(SYNTHETIC_TODAY.year, SYNTHETIC_TODAY.month)
    const todays = grid.flat().filter(cell => cell.isToday)
    expect(todays).toHaveLength(1)
    expect(todays[0]?.day).toBe(SYNTHETIC_TODAY.day)
  })
})

describe('synthetic dashboard fixtures', () => {
  it('provides a NAV series for every range chip with ordered x labels', () => {
    for (const range of NAV_RANGES) {
      const series = NAV_SERIES_BY_RANGE[range]
      expect(series.points.length).toBeGreaterThan(1)
      expect(series.min).toBeLessThan(series.max)
      for (const point of series.points) {
        expect(point).toBeGreaterThanOrEqual(series.min)
        expect(point).toBeLessThanOrEqual(series.max)
      }
    }
    expect(NAV_SERIES_BY_RANGE['1月'].xLabels).toEqual(['8/1', '8/8', '8/15', '8/22', '8/29'])
  })

  it('gives every dashboard its own composer placeholder', () => {
    const dashboards: DashboardId[] = ['trading', 'calendar', 'portfolio']
    expect(new Set(dashboards.map(dashboard => COMPOSER_PLACEHOLDERS[dashboard])).size).toBe(3)
  })

  it('splits replies into chunks that reassemble', () => {
    const chunks = replyChunks('abcdef', 2)
    expect(chunks.join('')).toBe('abcdef')
  })
})
