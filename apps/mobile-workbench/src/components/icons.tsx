/** CSS-drawn icons: stable in weapp without icon fonts or SVG (unsupported in WXML). */

import { View } from '@tarojs/components'
import type { ReactElement } from 'react'

/** Chat-bubble icon for drawer session rows. */
export function ChatIcon(): ReactElement {
  return (
    <View className='icon-chat'>
      <View className='icon-chat-dot' />
      <View className='icon-chat-dot' />
      <View className='icon-chat-tail' />
    </View>
  )
}

/** Bottom-tab icons: two bar-chart flavors and a calendar. */
export function TabIcon(props: { kind: 'bars' | 'calendar' | 'growth'; active: boolean }): ReactElement {
  if (props.kind === 'calendar') {
    return (
      <View className={props.active ? 'icon-cal icon-cal-active' : 'icon-cal'}>
        <View className='icon-cal-top' />
        <View className='icon-cal-body' />
      </View>
    )
  }
  const heights = props.kind === 'bars' ? [10, 18, 14] : [12, 20, 8]
  return (
    <View className='icon-bars'>
      {heights.map((height, index) => (
        <View
          key={index}
          className={props.active ? 'icon-bar icon-bar-active' : 'icon-bar'}
          style={{ height: `${height}px` }}
        />
      ))}
    </View>
  )
}

/** Cloud status icon for the drawer footer. */
export function CloudIcon(): ReactElement {
  return (
    <View className='icon-cloud'>
      <View className='icon-cloud-puff' />
      <View className='icon-cloud-base' />
    </View>
  )
}

/** Circular dark send button with a CSS paper plane (avoids emoji fonts). */
export function PlaneIcon(): ReactElement {
  return (
    <View className='icon-plane'>
      <View className='icon-plane-body' />
      <View className='icon-plane-fold' />
    </View>
  )
}

/** Portfolio entry tile colors and glyphs. */
type TileStyle = { color: 'green' | 'blue' | 'orange' | 'purple'; glyph: 'person' | 'doc' | 'bars' | 'folder' }

/** Colored tile icon for the portfolio entry grid. */
export function TileIcon(props: TileStyle): ReactElement {
  return (
    <View className={`icon-tile icon-tile-${props.color}`}>
      {props.glyph === 'person' ? (
        <View className='icon-person'>
          <View className='icon-person-head' />
          <View className='icon-person-body' />
        </View>
      ) : null}
      {props.glyph === 'doc' ? (
        <View className='icon-doc'>
          <View className='icon-doc-line' />
          <View className='icon-doc-line' />
          <View className='icon-doc-line' />
        </View>
      ) : null}
      {props.glyph === 'bars' ? (
        <View className='icon-minibars'>
          <View className='icon-minibar' style={{ height: '8px' }} />
          <View className='icon-minibar' style={{ height: '14px' }} />
          <View className='icon-minibar' style={{ height: '10px' }} />
        </View>
      ) : null}
      {props.glyph === 'folder' ? (
        <View className='icon-folder'>
          <View className='icon-folder-tab' />
          <View className='icon-folder-body' />
        </View>
      ) : null}
    </View>
  )
}
