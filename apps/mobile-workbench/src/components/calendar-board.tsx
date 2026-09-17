/** Calendar dashboard: month switcher, 周/月/学期 views, today highlight, and today's courses. */

import { View, Text } from '@tarojs/components'
import { useState, type ReactElement } from 'react'
import { buildMonthGrid, SYNTHETIC_TODAY, weekDates } from '../data/calendar.ts'
import { SYNTHETIC_CALENDAR } from '../data/synthetic.ts'

/** The teaching-calendar board body under the 教学日历 tab. */
export function CalendarBoard(): ReactElement {
  const [monthOffset, setMonthOffset] = useState(0)
  const [view, setView] = useState<(typeof SYNTHETIC_CALENDAR.viewTabs)[number]>('月')
  const clamped = Math.max(-24, Math.min(24, monthOffset))
  const total = SYNTHETIC_TODAY.month - 1 + clamped
  const year = SYNTHETIC_TODAY.year + Math.floor(total / 12)
  const month = (((total % 12) + 12) % 12) + 1
  const isCurrentMonth = clamped === 0
  const monthLabel = `${year}年${month}月`

  const week = isCurrentMonth
    ? weekDates(SYNTHETIC_TODAY.year, SYNTHETIC_TODAY.month, SYNTHETIC_TODAY.day)
    : weekDates(year, month, 15)
  const monthGrid = buildMonthGrid(year, month)

  return (
    <View>
      <View className='month-switcher'>
        <Text className='month-arrow' onClick={() => setMonthOffset(offset => offset - 1)}>‹</Text>
        <Text className='month-label'>{monthLabel}</Text>
        <Text className='month-arrow' onClick={() => setMonthOffset(offset => offset + 1)}>›</Text>
      </View>
      <View className='view-tabs'>
        {SYNTHETIC_CALENDAR.viewTabs.map(name => (
          <View key={name} className={name === view ? 'chip chip-active' : 'chip'} onClick={() => setView(name)}>
            <Text className={name === view ? 'chip-text chip-text-active' : 'chip-text'}>{name}</Text>
          </View>
        ))}
      </View>

      <View className='card'>
        <View className='week-head'>
          {SYNTHETIC_CALENDAR.weekHeader.map(name => (
            <Text key={name} className='week-head-cell'>{name}</Text>
          ))}
        </View>
        {view === '月' ? (
          monthGrid.map((weekInGrid, weekIndex) => (
            <View key={weekIndex} className='week-row'>
              {weekInGrid.map(cell => (
                <View key={`${cell.month}-${cell.day}`} className='week-cell'>
                  <Text
                    className={
                      !cell.inMonth
                        ? 'week-day week-day-out'
                        : cell.isToday
                          ? 'week-day week-day-today'
                          : 'week-day'
                    }
                  >
                    {cell.day}
                  </Text>
                  {cell.isToday ? <View className='week-dot' /> : null}
                </View>
              ))}
            </View>
          ))
        ) : (
          <View className='week-row'>
            {week.map(cell => (
              <View key={`${cell.month}-${cell.day}`} className='week-cell'>
                <Text className={cell.isToday ? 'week-day week-day-today' : 'week-day'}>{cell.day}</Text>
                {SYNTHETIC_CALENDAR.courseDotDays.includes(cell.day) && cell.inMonth ? <View className='week-dot' /> : null}
              </View>
            ))}
          </View>
        )}
      </View>

      <View className='card'>
        <View className='card-row'>
          <Text className='section-title-inline'>今日课程</Text>
          <Text className='pending-prep'>{SYNTHETIC_CALENDAR.pendingPrep} ›</Text>
        </View>
        {SYNTHETIC_CALENDAR.todayCourses.map(course => (
          <View key={course.section} className='course-row'>
            <View className={course.color === 'green' ? 'course-bar course-bar-green' : 'course-bar course-bar-blue'} />
            <Text className='course-time'>{course.time}</Text>
            <View className='course-info'>
              <Text className='course-name'>{course.name}</Text>
              <Text className='course-klass'>{course.klass} · {course.section}</Text>
            </View>
            <Text className='course-chevron'>›</Text>
          </View>
        ))}
      </View>
      <Text className='synthetic-note'>演示数据 · 非真实课表</Text>
    </View>
  )
}
