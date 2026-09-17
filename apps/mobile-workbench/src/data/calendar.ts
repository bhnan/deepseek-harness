/** Calendar grid helpers over a fixed synthetic "today" (2026-09-16); pure and testable. */

/** The synthetic today used across calendar views. */
export const SYNTHETIC_TODAY = { year: 2026, month: 9, day: 16 } as const

/** One calendar cell. */
export interface CalendarDay {
  readonly year: number
  readonly month: number
  readonly day: number
  /** Inside the viewed month (not a leading/trailing filler). */
  readonly inMonth: boolean
  /** The synthetic today. */
  readonly isToday: boolean
}

/** Monday-first week of cells. */
export type CalendarWeek = readonly CalendarDay[]

/**
 * List the seven Monday-first dates of the week containing one date.
 * @param year - viewed year.
 * @param month - viewed month, 1-based.
 * @param day - viewed day, 1-based.
 * @returns exactly seven consecutive cells, Monday first.
 */
export function weekDates(year: number, month: number, day: number): readonly CalendarDay[] {
  const anchor = new Date(year, month - 1, day)
  const weekdayMondayFirst = (anchor.getDay() + 6) % 7
  const monday = new Date(year, month - 1, day - weekdayMondayFirst)
  return Array.from({ length: 7 }, (_, offset) => {
    const current = new Date(monday.getFullYear(), monday.getMonth(), monday.getDate() + offset)
    return toCell(current, year, month)
  })
}

/**
 * Build the Monday-first month grid covering every day of one month.
 * @param year - viewed year.
 * @param month - viewed month, 1-based.
 * @returns complete weeks only; leading/trailing days come from neighboring months.
 */
export function buildMonthGrid(year: number, month: number): readonly CalendarWeek[] {
  const first = new Date(year, month - 1, 1)
  const gridStart = new Date(first.getFullYear(), first.getMonth(), 1 - ((first.getDay() + 6) % 7))
  const daysInMonth = new Date(year, month, 0).getDate()
  const weeks: CalendarWeek[] = []
  let cursor = new Date(gridStart)
  do {
    const weekStart = new Date(cursor.getFullYear(), cursor.getMonth(), cursor.getDate())
    const week: CalendarDay[] = []
    for (let offset = 0; offset < 7; offset += 1) {
      week.push(toCell(new Date(weekStart.getFullYear(), weekStart.getMonth(), weekStart.getDate() + offset), year, month))
    }
    weeks.push(week)
    cursor = new Date(weekStart.getFullYear(), weekStart.getMonth(), weekStart.getDate() + 7)
  } while (cursor.getMonth() === month - 1 && cursor.getDate() <= daysInMonth)
  return weeks
}

/**
 * Convert one Date to a cell.
 * @param date - absolute date.
 * @param viewedYear - month-grid year membership reference.
 * @param viewedMonth - month-grid month membership reference, 1-based.
 * @returns the cell with month membership and today flags.
 */
function toCell(date: Date, viewedYear: number, viewedMonth: number): CalendarDay {
  const isToday =
    date.getFullYear() === SYNTHETIC_TODAY.year && date.getMonth() + 1 === SYNTHETIC_TODAY.month && date.getDate() === SYNTHETIC_TODAY.day
  return {
    year: date.getFullYear(),
    month: date.getMonth() + 1,
    day: date.getDate(),
    inMonth: date.getMonth() + 1 === viewedMonth && date.getFullYear() === viewedYear,
    isToday,
  }
}
