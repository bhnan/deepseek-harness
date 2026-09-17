/** Trading dashboard: overview sub-tabs, headline values, NAV chart with range chips, and holdings. */

import { View, Text } from '@tarojs/components'
import { useState, type ReactElement } from 'react'
import { TrendChart } from './trend-chart.tsx'
import { NAV_RANGES, NAV_SERIES_BY_RANGE, SYNTHETIC_TRADING, type NavRange } from '../data/synthetic.ts'

/** Overview is the only populated sub-tab in this slice. */
type OverviewTab = (typeof SYNTHETIC_TRADING.overviewTabs)[number]

/** The trading board body under the 交易看板 tab. */
export function TradingBoard(): ReactElement {
  const [tab, setTab] = useState<OverviewTab>('概览')
  const [range, setRange] = useState<NavRange>('1月')
  const series = NAV_SERIES_BY_RANGE[range]

  return (
    <View>
      <View className='subtabs'>
        {SYNTHETIC_TRADING.overviewTabs.map(name => (
          <View key={name} className={name === tab ? 'subtab subtab-active' : 'subtab'} onClick={() => setTab(name)}>
            <Text className='subtab-text'>{name}</Text>
          </View>
        ))}
      </View>

      {tab === '概览' ? (
        <View>
          <View className='card'>
            <View className='card-row'>
              <Text className='card-title'>{SYNTHETIC_TRADING.portfolioName} ▾</Text>
              <Text className='card-link'>…</Text>
            </View>
            <View className='assets-row'>
              <View>
                <Text className='assets-label'>总资产(元)</Text>
                <Text className='assets-value'>¥ {SYNTHETIC_TRADING.totalAssets.toLocaleString()}</Text>
                <Text className='assets-initial'>初始资金 ¥ {SYNTHETIC_TRADING.initialCapital.toLocaleString()}</Text>
              </View>
              <View className='assets-right'>
                <Text className='assets-label'>累计收益</Text>
                <Text className='assets-gain'>+{SYNTHETIC_TRADING.totalReturnPct}%</Text>
              </View>
            </View>
          </View>

          <View className='card chart-card'>
            <View className='card-row'>
              <Text className='section-title-inline'>净值走势</Text>
              <View className='chips'>
                {NAV_RANGES.map(name => (
                  <View key={name} className={name === range ? 'chip chip-active' : 'chip'} onClick={() => setRange(name)}>
                    <Text className={name === range ? 'chip-text chip-text-active' : 'chip-text'}>{name}</Text>
                  </View>
                ))}
              </View>
            </View>
            <TrendChart canvasId='nav-chart' series={series} dots={false} width={330} height={150} />
          </View>

          <View className='card'>
            <View className='card-row'>
              <Text className='section-title-inline'>持仓个股</Text>
              <Text className='card-link-green'>查看全部 ›</Text>
            </View>
            {SYNTHETIC_TRADING.holdings.map(holding => (
              <View key={holding.code} className='holding-row'>
                <Text className='holding-name'>{holding.name}</Text>
                <Text className='holding-code'>{holding.code}</Text>
                <Text className='holding-price'>{holding.price.toFixed(2)}</Text>
                <Text className='holding-change'>+{holding.changePct}%</Text>
              </View>
            ))}
          </View>
          <Text className='synthetic-note'>演示数据 · 非真实行情</Text>
        </View>
      ) : (
        <View className='card card-placeholder'>
          <Text className='placeholder-title'>{tab}</Text>
          <Text className='placeholder-text'>
            {tab === '组合' ? '组合列表将在接入真实数据后展示' : '信号摘要将在接入真实数据后展示'}
          </Text>
        </View>
      )}
    </View>
  )
}
