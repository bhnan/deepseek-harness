/** Project-grouped session drawer: create, switch, and see the selected session. */

import { ScrollView, Text, View } from '@tarojs/components'
import type { ReactElement } from 'react'
import { projectGroups, type WorkbenchSession } from '../state/workbench.ts'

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

/** Render one overlay drawer listing sessions grouped by project. */
export function SessionDrawer(props: SessionDrawerProps): ReactElement {
  if (!props.open) return <View />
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
          {projectGroups(props.sessions).map(group => (
            <View key={group.projectId} className='drawer-group'>
              <Text className='drawer-group-title'>{group.projectTitle}</Text>
              {group.sessions.map(session => (
                <View
                  key={session.id}
                  className={session.id === props.selectedSessionId ? 'drawer-item drawer-item-active' : 'drawer-item'}
                  onClick={() => props.onSelect(session.id)}
                >
                  <Text className='drawer-item-title'>{session.title}</Text>
                  {session.id === props.selectedSessionId ? <Text className='drawer-item-check'>✓</Text> : null}
                </View>
              ))}
            </View>
          ))}
          {props.sessions.length === 0 ? <Text className='drawer-empty'>暂无会话,请新建</Text> : null}
        </ScrollView>
      </View>
    </View>
  )
}
