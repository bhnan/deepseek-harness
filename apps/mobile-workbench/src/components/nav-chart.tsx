/** Canvas line chart for the synthetic NAV series; the slice's chart-compatibility probe. */

import { Canvas } from '@tarojs/components'
import Taro from '@tarojs/taro'
import { useEffect, type ReactElement } from 'react'

/** Chart inputs. */
export interface NavChartProps {
  /** Canvas id inside the page; must be unique. */
  readonly canvasId: string
  /** NAV values, index order = time order. */
  readonly points: readonly number[]
  /** CSS canvas width in rpx-derived px. */
  readonly width: number
  /** CSS canvas height in rpx-derived px. */
  readonly height: number
}

/**
 * Draw the NAV polyline after layout. The canvas 2D API surface exercised here
 * (createCanvasContext, stroke, gradient fill) is the compatibility probe the
 * delivery plan requires before a real charting library is chosen.
 */
export function NavChart(props: NavChartProps): ReactElement {
  useEffect(() => {
    const context = Taro.createCanvasContext(props.canvasId)
    const { points, width, height } = props
    if (points.length < 2) return
    const pad = 8
    const min = Math.min(...points)
    const max = Math.max(...points)
    const span = max - min === 0 ? 1 : max - min
    const stepX = (width - pad * 2) / (points.length - 1)
    const toXY = (value: number, index: number): { x: number; y: number } => ({
      x: pad + index * stepX,
      y: pad + (1 - (value - min) / span) * (height - pad * 2),
    })

    context.beginPath()
    points.forEach((value, index) => {
      const { x, y } = toXY(value, index)
      if (index === 0) context.moveTo(x, y)
      else context.lineTo(x, y)
    })
    context.setStrokeStyle('#10b981')
    context.setLineWidth(2)
    context.stroke()

    // Area fill under the line for the prototype's gradient look.
    const last = toXY(points[points.length - 1] ?? min, points.length - 1)
    const first = toXY(points[0] ?? min, 0)
    context.lineTo(last.x, height - pad)
    context.lineTo(first.x, height - pad)
    context.closePath()
    context.setGlobalAlpha(0.12)
    context.setFillStyle('#10b981')
    context.fill()
    context.setGlobalAlpha(1)
    context.draw()
  }, [props])

  return <Canvas canvasId={props.canvasId} id={props.canvasId} style={{ width: `${props.width}px`, height: `${props.height}px` }} />
}
