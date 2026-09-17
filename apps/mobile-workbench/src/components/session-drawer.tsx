/** Project-grouped session drawer: create, switch, collapse groups, and see sync status. */

import { ScrollView, Text, View } from '@tarojs/components'
import { useState, type ReactElement } from 'react'
import { projectGroups, type WorkbenchSession } from '../state/workbench.ts'
import { ChatIcon, CloudIcon } from './icons.tsx'
import { SYNTHETIC_SYNC_STATUS } from '../data/synthetic.ts'

/** Drawer presentation facts. */
export interface SessionDrawerProps {
  /** Whether the drawer overlays the page. */
  readonly open: boolean
  /** All sessions, real or synthetic. */
  readonly sessions: readonly WorkbenchSession[]
  /** Currently selected session id. */
  readonly selectedSessionId: string | undefined
  /** Session pick handler. */
  readonly onSelect: (sessionId: string) => void
  /** New-session handler. */
  readonly onCreate: () => void
  /** Close handler. */
  readonly onClose: () => void
}

/** Render one full-height drawer listing sessions grouped by collapsible projects. */
export function SessionDrawer(props: SessionDrawerProps): ReactElement {
  const [collapsed, setCollapsed] = useState<ReadonlySet<string>>(new Set())
  if (!props.open) return <View />

  const toggleGroup = (projectId: string): void => {
    setCollapsed((previous) => {
      const next = new Set(previous)
      if (next.has(projectId)) next.delete(projectId)
      else next.add(projectId)
      return next
    })
  }

  return (
    <View className='drawer-mask' onClick={props.onClose}>
      <View className='drawer-panel' onClick={event => event.stopPropagation()}>
        <View className='drawer-head'>
          <Text className='drawer-title'>会话</Text>
          <Text className='drawer-close' onClick={props.onClose}>✕</Text>
        </View>
        <View className='drawer-new' onClick={props.onCreate}>
          <Text className='drawer-new-text'>+ 新建会话</Text>
        </View>
        <ScrollView scrollY className='drawer-scroll'>
          {projectGroups(props.sessions).map((group) => {
            const isCollapsed = collapsed.has(group.projectId)
            return (
              <View key={group.projectId} className='drawer-group'>
                <View className='drawer-group-head' onClick={() => toggleGroup(group.projectId)}>
                  <Text className='drawer-group-title'>{group.projectTitle}</Text>
                  <Text className='drawer-group-chevron'>{isCollapsed ? '›' : '⌄'}</Text>
                </View>
                {isCollapsed
                  ? null
                  : group.sessions.map(session => (
                    <View
                      key={session.id}
                      className={session.id === props.selectedSessionId ? 'drawer-item drawer-item-active' : 'drawer-item'}
                      onClick={() => props.onSelect(session.id)}
                    >
                      <View className='drawer-item-left'>
                        <ChatIcon />
                        <Text className='drawer-item-title'>{session.title}</Text>
                      </View>
                      {session.id === props.selectedSessionId ? <Text className='drawer-item-check'>✓</Text> : null}
                    </View>
                  ))}
              </View>
            )
          })}
          {props.sessions.length === 0 ? <Text className='drawer-empty'>暂无会话,请新建</Text> : null}
        </ScrollView>
        {SYNTHETIC_SYNC_STATUS.connected ? (
          <View className='drawer-footer'>
            <CloudIcon />
            <Text className='drawer-footer-text'>云端已连接 · 更新时间 {SYNTHETIC_SYNC_STATUS.updatedAt}</Text>
          </View>
        ) : null}
      </View>
    </View>
  )
}
