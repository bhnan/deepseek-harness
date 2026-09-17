/** Persistent composer: selected-session label, draft input, and the expanded conversation sheet. */

import { Input, ScrollView, Text, View } from '@tarojs/components'
import type { ReactElement } from 'react'
import type { ChatMessage } from '../state/workbench.ts'
import { PlaneIcon } from './icons.tsx'

/** Composer inputs. */
export interface ComposerProps {
  /** Draft text shown in the input. */
  readonly draft: string
  /** Placeholder copy for the selected dashboard. */
  readonly placeholder: string
  /** Selected session title for the context label; undefined when nothing is selected. */
  readonly selectedSessionTitle: string | undefined
  /** Whether the conversation sheet is expanded over the dashboard. */
  readonly chatOpen: boolean
  /** Whether the sheet fills the screen. */
  readonly chatFull: boolean
  /** Conversation history for the selected session. */
  readonly messages: readonly ChatMessage[]
  /** Whether the selected session is receiving a stream. */
  readonly streaming: boolean
  /** Draft edit handler. */
  readonly onDraftChange: (text: string) => void
  /** Send handler. */
  readonly onSend: () => void
  /** Sheet toggle handler. */
  readonly onToggleChat: () => void
  /** Full-screen toggle handler. */
  readonly onToggleFull: () => void
}

/** Render the conversation sheet (when open) plus the always-visible composer row. */
export function Composer(props: ComposerProps): ReactElement {
  const disabled = props.selectedSessionTitle === undefined
  return (
    <View>
      {props.chatOpen ? (
        <View className={props.chatFull ? 'chat-sheet chat-sheet-full' : 'chat-sheet'}>
          <View className='chat-sheet-head'>
            <Text className='chat-sheet-title'>会话 · {props.selectedSessionTitle ?? '未选择'}</Text>
            <View className='chat-sheet-actions'>
              <Text className='chat-sheet-action' onClick={props.onToggleFull}>{props.chatFull ? '退出全屏' : '全屏'}</Text>
              <Text className='chat-sheet-action' onClick={props.onToggleChat}>收起</Text>
            </View>
          </View>
          <ScrollView scrollY className='chat-history' scrollTop={props.messages.length * 10_000}>
            {props.messages.length === 0 ? <Text className='chat-empty'>还没有消息,发第一条试试</Text> : null}
            {props.messages.map(message => (
              <View key={message.id} className={message.role === 'user' ? 'bubble-row bubble-row-user' : 'bubble-row bubble-row-assistant'}>
                {message.role === 'assistant' ? (
                  <View className='assistant-avatar'><Text className='assistant-avatar-text'>助</Text></View>
                ) : null}
                <View className={message.role === 'user' ? 'bubble bubble-user' : 'bubble bubble-assistant'}>
                  <Text className='bubble-text'>{message.text}{message.streaming === true ? '▍' : ''}</Text>
                </View>
              </View>
            ))}
          </ScrollView>
        </View>
      ) : null}
      <View className='composer'>
        <View className='composer-session' onClick={props.onToggleChat}>
          <Text className='composer-session-text'>
            {props.selectedSessionTitle === undefined ? '会话:未选择(点按抽屉选择)' : `会话:${props.selectedSessionTitle}`}
          </Text>
          <Text className='composer-session-chevron'>›</Text>
        </View>
        <View className='composer-row'>
          <Input
            className='composer-input'
            value={props.draft}
            placeholder={disabled ? '先选择会话…' : props.placeholder}
            disabled={disabled}
            adjustPosition
            cursorSpacing={16}
            onInput={event => props.onDraftChange(event.detail.value)}
            onConfirm={props.onSend}
          />
          <View
            className={disabled || props.draft === '' ? 'composer-send composer-send-disabled' : 'composer-send'}
            onClick={props.onSend}
          >
            {props.streaming ? <Text className='composer-sending'>…</Text> : <PlaneIcon />}
          </View>
        </View>
      </View>
    </View>
  )
}
