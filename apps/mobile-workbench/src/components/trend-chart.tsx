/** Canvas line chart with axis ticks: the NAV trend and the score trend renderer. */

import { Canvas } from '@tarojs/components'
import Taro from '@tarojs/taro'
import { useEffect, type ReactElement } from 'react'
import type { NavSeries } from '../data/synthetic.ts'

/** Chart inputs. */
export interface TrendChartProps {
  /** Canvas id inside the page; must be unique per chart instance. */
  readonly canvasId: string
  /** Series with points and axis labels. */
  readonly series: NavSeries
  /** Whether to draw a dot per point (score trend) or a plain line (NAV). */
  readonly dots: boolean
  /** CSS canvas width in px. */
  readonly width: number
  /** CSS canvas height in px. */
  readonly height: number
}

/** Horizontal tick count including both ends. */
const TICK_COUNT = 5

/**
 * Draw the trend after layout: y ticks on the left, x labels on the bottom,
 * gradient area fill, and optional point markers. Canvas 2D via the legacy
 * createCanvasContext keeps weapp compatibility without a charting library.
 */
export function TrendChart(props: TrendChartProps): ReactElement {
  useEffect(() => {
    const context = Taro.createCanvasContext(props.canvasId)
    const { points, xLabels, min, max, decimals } = props.series
    if (points.length < 2) return
    const width = props.width
    const height = props.height
    const padLeft = 34
    const padRight = 10
    const padTop = 10
    const padBottom = 22
    const plotWidth = width - padLeft - padRight
    const plotHeight = height - padTop - padBottom
    const span = max - min === 0 ? 1 : max - min
    const toXY = (value: number, index: number): { x: number; y: number } => ({
      x: padLeft + (index * plotWidth) / (points.length - 1),
      y: padTop + (1 - (value - min) / span) * plotHeight,
    })

    context.setFontSize(9)
    context.setFillStyle('#9ca3af')
    context.setTextAlign('right')

    // Horizontal gridlines with y tick labels.
    for (let tick = 0; tick < TICK_COUNT; tick += 1) {
      const value = min + (span * tick) / (TICK_COUNT - 1)
      const { y } = toXY(value, 0)
      context.setStrokeStyle('#f3f4f6')
      context.setLineWidth(1)
      context.beginPath()
      context.moveTo(padLeft, y)
      context.lineTo(width - padRight, y)
      context.stroke()
      context.fillText(value.toFixed(decimals), padLeft - 4, y + 3)
    }

    // X labels spread across the bottom.
    context.setTextAlign('center')
    const labelCount = xLabels.length
    xLabels.forEach((label, index) => {
      const x = labelCount === 1 ? padLeft + plotWidth / 2 : padLeft + (index * plotWidth) / (labelCount - 1)
      context.fillText(label, x, height - 8)
    })

    // Area fill under the line.
    context.beginPath()
    points.forEach((value, index) => {
      const { x, y } = toXY(value, index)
      if (index === 0) context.moveTo(x, y)
      else context.lineTo(x, y)
    })
    const last = toXY(points[points.length - 1] ?? min, points.length - 1)
    const first = toXY(points[0] ?? min, 0)
    context.lineTo(last.x, padTop + plotHeight)
    context.lineTo(first.x, padTop + plotHeight)
    context.closePath()
    context.setGlobalAlpha(0.12)
    context.setFillStyle('#10b981')
    context.fill()
    context.setGlobalAlpha(1)

    // The line itself.
    context.beginPath()
    points.forEach((value, index) => {
      const { x, y } = toXY(value, index)
      if (index === 0) context.moveTo(x, y)
      else context.lineTo(x, y)
    })
    context.setStrokeStyle('#10b981')
    context.setLineWidth(2)
    context.stroke()

    if (props.dots) {
      context.setFillStyle('#10b981')
      points.forEach((value, index) => {
        const { x, y } = toXY(value, index)
        context.beginPath()
        context.arc(x, y, 2.5, 0, Math.PI * 2)
        context.fill()
      })
    }

    context.draw()
  }, [props])

  return <Canvas canvasId={props.canvasId} id={props.canvasId} style={{ width: `${props.width}px`, height: `${props.height}px` }} />
}
