/** Synthetic data for the first slice: sessions, trading values, calendar, portfolio, and canned replies. No server calls yet. */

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

/** Composer placeholder per dashboard, mirroring the prototype's copy. */
export const COMPOSER_PLACEHOLDERS: Readonly<Record<DashboardId, string>> = {
  trading: '问问这个组合…',
  calendar: '问问教学相关问题…',
  portfolio: '问问班级情况…',
}

/** Last cloud-sync line shown in the drawer footer (synthetic until the gateway connects). */
export const SYNTHETIC_SYNC_STATUS = { connected: true, updatedAt: '15:00' } as const

/** Trading dashboard headline values (synthetic; illustrative only). */
export const SYNTHETIC_TRADING = {
  portfolioName: 'PE_TTM 模拟组合',
  totalAssets: 1_019_573,
  totalReturnPct: 1.96,
  initialCapital: 1_000_000,
  overviewTabs: ['概览', '组合', '信号'] as const,
  holdings: [
    { name: '工商银行', code: '601398', price: 5.42, changePct: 1.31 },
    { name: '国轩高科', code: '002074', price: 24.18, changePct: 2.87 },
  ],
} as const

/** NAV time ranges shown as chips; 1月 is the default like the prototype. */
export const NAV_RANGES = ['1周', '1月', '3月', '1年'] as const
export type NavRange = (typeof NAV_RANGES)[number]

/** One NAV series with presentation-ready axis labels. */
export interface NavSeries {
  readonly points: readonly number[]
  readonly xLabels: readonly string[]
  readonly min: number
  readonly max: number
  readonly decimals: number
}

/** Precomputed synthetic NAV series per range (deterministic; no runtime randomness). */
export const NAV_SERIES_BY_RANGE: Readonly<Record<NavRange, NavSeries>> = {
  '1周': {
    points: [1.052, 1.055, 1.051, 1.058, 1.061, 1.059, 1.066],
    xLabels: ['9/10', '9/11', '9/12', '9/13', '9/14', '9/15', '9/16'],
    min: 1.048,
    max: 1.068,
    decimals: 3,
  },
  '1月': {
    points: [
      1.0, 1.004, 0.998, 1.011, 1.008, 1.016, 1.022, 1.018, 1.027, 1.031,
      1.038, 1.044, 1.041, 1.052, 1.06, 1.057, 1.066, 1.073, 1.08, 1.096,
    ],
    xLabels: ['8/1', '8/8', '8/15', '8/22', '8/29'],    min: 0.98,
    max: 1.1,
    decimals: 2,
  },
  '3月': {
    points: [
      0.972, 0.981, 0.978, 0.99, 0.985, 0.998, 1.004, 1.0, 1.013, 1.02,
      1.016, 1.029, 1.037, 1.044, 1.052, 1.06, 1.071, 1.079, 1.088, 1.096,
    ],
    xLabels: ['6/16', '7/8', '7/30', '8/20', '9/12'],
    min: 0.96,
    max: 1.1,
    decimals: 2,
  },
  '1年': {
    points: [0.912, 0.93, 0.921, 0.944, 0.958, 0.951, 0.972, 0.988, 0.981, 1.004, 1.021, 1.013, 1.038, 1.055, 1.047, 1.07, 1.084, 1.096],
    xLabels: ['9/16', '11/16', '1/16', '3/16', '5/16', '7/16', '9/16'],
    min: 0.9,
    max: 1.1,
    decimals: 2,
  },
}

/** Student-portfolio dashboard values (synthetic; illustrative only). */
export const SYNTHETIC_PORTFOLIO = {
  className: '初一(1)班',
  stats: [
    { label: '班级学生', value: '40 人' },
    { label: '任教班级', value: '8 个' },
    { label: '近30天未交', value: '6 人次', accent: 'red' },
    { label: '已录考试', value: '3 场' },
  ],
  trend: {
    points: [62, 65, 70, 68, 74, 80, 84, 92],
    xLabels: ['6/1', '6/15', '7/1', '7/15', '8/1', '8/15', '9/1'],
    min: 40,
    max: 100,
    decimals: 0,
  } as NavSeries,
  entries: [
    { key: 'students', title: '学生档案', subtitle: '班级整体信息', color: 'green' },
    { key: 'homework', title: '作业台账', subtitle: '作业布置与完成', color: 'blue' },
    { key: 'analysis', title: '学情分析', subtitle: '多维度学习分析', color: 'orange' },
    { key: 'materials', title: '成长素材', subtitle: '课堂与活动记录', color: 'purple' },
  ],
} as const

/** One synthetic course on the calendar dashboard. */
export interface SyntheticCourse {
  readonly time: string
  readonly name: string
  readonly klass: string
  readonly section: string
  readonly color: 'green' | 'blue'
}

/** Calendar dashboard fixtures. */
export const SYNTHETIC_CALENDAR = {
  monthLabel: '2026年9月',
  weekHeader: ['一', '二', '三', '四', '五', '六', '日'],
  viewTabs: ['周', '月', '学期'] as const,
  /** Days of the viewed week carrying course dots, by day-of-month. */
  courseDotDays: [15, 16, 17] as readonly number[],
  pendingPrep: '待备课 2 节',
  todayCourses: [
    { time: '08:00', name: '道德与法治', klass: '初一(1)班', section: '第一节', color: 'green' },
    { time: '10:00', name: '道德与法治', klass: '四年级(1)班', section: '第三节', color: 'blue' },
  ] as readonly SyntheticCourse[],
} as const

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
