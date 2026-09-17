/** Synthetic data for the first slice: sessions, trading values, and canned replies. No server calls yet. */

import type { DashboardId, WorkbenchSession } from '../state/workbench.ts'

/** Drawer fixtures: two projects with two sessions each, mirroring the prototype. */
export const SYNTHETIC_SESSIONS: readonly WorkbenchSession[] = [
  { id: 'syn-weekly-review', projectId: 'p-trading', projectTitle: '交易研究', title: '每周策略复盘' },
  { id: 'syn-portfolio-analysis', projectId: 'p-trading', projectTitle: '交易研究', title: '组合收益分析' },
  { id: 'syn-lesson-prep', projectId: 'p-teaching', projectTitle: '教学工作', title: '本周备课安排' },
  { id: 'syn-growth-records', projectId: 'p-teaching', projectTitle: '教学工作', title: '学生成长记录' },
]

/** Bottom-tab labels in navigation order. */
export const DASHBOARD_TITLES: Readonly<Record<DashboardId, string>> = {
  trading: '交易看板',
  calendar: '教学日历',
  portfolio: '成长档案',
}

/** Trading dashboard headline values (synthetic; illustrative only). */
export const SYNTHETIC_TRADING = {
  portfolioName: 'PE_TTM 模拟组合',
  totalAssets: 1_019_573,
  totalReturnPct: 1.96,
  initialCapital: 1_000_000,
  holdings: [
    { name: '工商银行', code: '601398', price: 5.42, changePct: 1.31 },
    { name: '国轩高科', code: '002074', price: 24.18, changePct: 2.87 },
  ],
} as const

/** NAV series the slice chart draws (weekly synthetic points). */
export const SYNTHETIC_NAV_SERIES: readonly number[] = [
  1.0, 1.004, 0.998, 1.011, 1.008, 1.016, 1.022, 1.018, 1.027, 1.031, 1.038, 1.044, 1.041, 1.052, 1.06, 1.057, 1.066, 1.073, 1.08, 1.096,
]

/** Canned assistant reply the synthetic stream emits chunk by chunk. */
export const SYNTHETIC_REPLY = '已收到你的问题。当前为小程序首切片演示:会话与看板数据均为合成数据,尚未连接移动网关。下一步将接入 owner 登录与 DSH RPC 通道。'

/**
 * Split a reply into stream chunks.
 * @param text - full reply text.
 * @param chunkLength - characters per chunk.
 * @returns the ordered chunks.
 */
export function replyChunks(text: string, chunkLength: number = 6): readonly string[] {
  const chunks: string[] = []
  for (let at = 0; at < text.length; at += chunkLength) chunks.push(text.slice(at, at + chunkLength))
  return chunks
}
