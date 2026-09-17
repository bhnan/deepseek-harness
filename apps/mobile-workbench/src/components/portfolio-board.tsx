/** Student-portfolio dashboard: class selector, stat tiles, score trend, and the 2x2 entry grid. */

import { View, Text } from '@tarojs/components'
import { useState, type ReactElement } from 'react'
import { TrendChart } from './trend-chart.tsx'
import { TileIcon } from './icons.tsx'
import { SYNTHETIC_PORTFOLIO } from '../data/synthetic.ts'

const ENTRY_GLYPHS = ['person', 'doc', 'bars', 'folder'] as const

/** The growth-portfolio board body under the 成长档案 tab. */
export function PortfolioBoard(): ReactElement {
  const [className, setClassName] = useState<string>(SYNTHETIC_PORTFOLIO.className)
  const [pickerOpen, setPickerOpen] = useState(false)
  const classNames = ['初一(1)班', '初一(2)班', '初二(1)班']

  return (
    <View>
      <View className='class-picker'>
        <Text className='class-picker-text' onClick={() => setPickerOpen(open => !open)}>{className} ▾</Text>
        {pickerOpen ? (
          <View className='class-picker-menu'>
            {classNames.map(name => (
              <Text
                key={name}
                className={name === className ? 'class-option class-option-active' : 'class-option'}
                onClick={() => {
                  setClassName(name)
                  setPickerOpen(false)
                }}
              >
                {name}
              </Text>
            ))}
          </View>
        ) : null}
      </View>

      <View className='stat-grid'>
        {SYNTHETIC_PORTFOLIO.stats.map(stat => (
          <View key={stat.label} className='stat-tile'>
            <Text className='stat-label'>{stat.label}</Text>
            <Text className={'accent' in stat && stat.accent === 'red' ? 'stat-value stat-value-red' : 'stat-value'}>{stat.value}</Text>
          </View>
        ))}
      </View>

      <View className='card'>
        <View className='card-row'>
          <Text className='section-title-inline'>近期成绩趋势</Text>
          <Text className='card-link-green'>›</Text>
        </View>
        <TrendChart canvasId='score-chart' series={SYNTHETIC_PORTFOLIO.trend} dots width={330} height={150} />
      </View>

      <View className='entry-grid'>
        {SYNTHETIC_PORTFOLIO.entries.map((entry, index) => (
          <View key={entry.key} className='entry-tile'>
            <TileIcon color={entry.color} glyph={ENTRY_GLYPHS[index] ?? 'doc'} />
            <View className='entry-text'>
              <Text className='entry-title'>{entry.title}</Text>
              <Text className='entry-subtitle'>{entry.subtitle}</Text>
            </View>
          </View>
        ))}
      </View>
      <Text className='synthetic-note'>演示数据 · 非真实学生记录</Text>
    </View>
  )
}
