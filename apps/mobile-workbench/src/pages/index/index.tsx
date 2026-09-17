/** Workbench main page: drawer, three dashboards, conversation sheet, composer, bottom navigation. */

import { View, Text, ScrollView } from '@tarojs/components'
import { useCallback, useEffect, useRef, useState, type ReactElement } from 'react'
import { SessionDrawer } from '../../components/session-drawer.tsx'
import { NavChart } from '../../components/nav-chart.tsx'
import { Composer } from '../../components/composer.tsx'
import { useWorkbenchDispatch, useWorkbenchState } from '../../workbench-context.tsx'
import { canSend, draftOf, messagesFor, type DashboardId } from '../../state/workbench.ts'
import { DASHBOARD_TITLES, SYNTHETIC_NAV_SERIES, SYNTHETIC_REPLY, SYNTHETIC_TRADING, replyChunks } from '../../data/synthetic.ts'
import './index.css'

/** Order and ids of the bottom tabs. */
const DASHBOARD_ORDER: readonly DashboardId[] = ['trading', 'calendar', 'portfolio']

/** The single workbench page. */
export default function Index(): ReactElement {
  const state = useWorkbenchState()
  const dispatch = useWorkbenchDispatch()
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [chatOpen, setChatOpen] = useState(false)
  const [chatFull, setChatFull] = useState(false)
  // Live streams keep running into their own session bucket after a switch,
  // mirroring "closing chat does not cancel a run".
  const timers = useRef(new Map<string, ReturnType<typeof setInterval>>())
  useEffect(() => {
    const pending = timers.current
    return () => {
      for (const timer of pending.values()) clearInterval(timer)
      pending.clear()
    }
  }, [])

  const selectedSession = state.sessions.find(session => session.id === state.selectedSessionId)
  const selectedTitle = selectedSession?.title
  const selectedMessages = messagesFor(state, state.selectedSessionId)
  const streaming = selectedMessages.some(message => message.streaming === true)

  const send = useCallback(() => {
    const sessionId = state.selectedSessionId
    if (sessionId === undefined || !canSend(state)) return
    const text = draftOf(state, sessionId).trim()
    if (text === '') return
    const messageId = `syn-${sessionId}-${state.messagesBySession[sessionId]?.length ?? 0}-${Date.now()}`
    dispatch({ type: 'messageSubmitted', sessionId, messageId, text })
    dispatch({ type: 'replyStarted', sessionId, messageId })
    dispatch({ type: 'draftChanged', sessionId, text: '' })
    setChatOpen(true)
    const chunks = replyChunks(SYNTHETIC_REPLY)
    let at = 0
    const timer = setInterval(() => {
      const chunk = chunks[at]
      at += 1
      if (chunk === undefined) {
        clearInterval(timer)
        timers.current.delete(messageId)
        dispatch({ type: 'replyFinished', sessionId, messageId })
        return
      }
      dispatch({ type: 'replyChunk', sessionId, messageId, chunk })
    }, 120)
    timers.current.set(messageId, timer)
  }, [state, dispatch])

  const createSession = useCallback(() => {
    const id = `syn-new-${Date.now()}`
    dispatch({ type: 'sessionCreated', session: { id, projectId: 'p-new', projectTitle: '未分组', title: `新会话 ${new Date().toLocaleTimeString()}` } })
    setDrawerOpen(false)
  }, [dispatch])

  return (
    <View className='page'>
      <View className='header'>
        <Text className='header-menu' onClick={() => setDrawerOpen(true)}>☰</Text>
        <Text className='header-title'>{DASHBOARD_TITLES[state.selectedDashboardId]}</Text>
        <Text className='header-spacer' />
      </View>

      <ScrollView scrollY className='body'>
        {state.selectedDashboardId === 'trading' ? (
          <View className='card'>
            <View className='card-row'>
              <Text className='card-title'>{SYNTHETIC_TRADING.portfolioName}</Text>
              <Text className='card-link'>…</Text>
            </View>
            <View className='assets-row'>
              <View>
                <Text className='assets-label'>总资产(元)</Text>
                <Text className='assets-value'>{SYNTHETIC_TRADING.totalAssets.toLocaleString()}</Text>
              </View>
              <View className='assets-right'>
                <Text className='assets-label'>累计收益</Text>
                <Text className='assets-gain'>+{SYNTHETIC_TRADING.totalReturnPct}%</Text>
              </View>
            </View>
            <View className='chart-block'>
              <Text className='section-title'>净值走势</Text>
              <NavChart canvasId='nav-chart' points={SYNTHETIC_NAV_SERIES} width={330} height={120} />
            </View>
            <View className='holdings'>
              <Text className='section-title'>持仓个股</Text>
              {SYNTHETIC_TRADING.holdings.map(holding => (
                <View key={holding.code} className='holding-row'>
                  <Text className='holding-name'>{holding.name} {holding.code}</Text>
                  <Text className='holding-price'>{holding.price.toFixed(2)}</Text>
                  <Text className='holding-change'>+{holding.changePct}%</Text>
                </View>
              ))}
            </View>
            <Text className='synthetic-note'>演示数据 · 非真实行情</Text>
          </View>
        ) : (
          <View className='card card-placeholder'>
            <Text className='placeholder-title'>{DASHBOARD_TITLES[state.selectedDashboardId]}</Text>
            <Text className='placeholder-text'>{state.selectedDashboardId === 'calendar' ? '教学日历数据适配器将在后续切片接入(外部 8787 应用)' : '成长档案数据适配器将在后续切片接入(外部 8797 应用)'}</Text>
          </View>
        )}
      </ScrollView>

      <View className='bottom-region'>
        <Composer
          draft={draftOf(state, state.selectedSessionId)}
          selectedSessionTitle={selectedTitle}
          chatOpen={chatOpen}
          chatFull={chatFull}
          messages={selectedMessages}
          streaming={streaming}
          onDraftChange={(text) => {
            if (state.selectedSessionId !== undefined) dispatch({ type: 'draftChanged', sessionId: state.selectedSessionId, text })
          }}
          onSend={send}
          onToggleChat={() => setChatOpen(open => !open)}
          onToggleFull={() => setChatFull(full => !full)}
        />
        <View className='tabbar'>
          {DASHBOARD_ORDER.map(dashboardId => (
            <View
              key={dashboardId}
              className={dashboardId === state.selectedDashboardId ? 'tab tab-active' : 'tab'}
              onClick={() => dispatch({ type: 'dashboardSelected', dashboardId })}
            >
              <Text className='tab-label'>{DASHBOARD_TITLES[dashboardId]}</Text>
            </View>
          ))}
        </View>
      </View>

      <SessionDrawer
        open={drawerOpen}
        sessions={state.sessions}
        selectedSessionId={state.selectedSessionId}
        onSelect={(sessionId) => {
          dispatch({ type: 'sessionSelected', sessionId })
          setDrawerOpen(false)
        }}
        onCreate={createSession}
        onClose={() => setDrawerOpen(false)}
      />
    </View>
  )
}
