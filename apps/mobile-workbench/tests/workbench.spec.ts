/** Behavior tests for the workbench state machine (the spec's selection, draft, and stream-routing invariants). */

import { describe, expect, it } from 'vitest'
import {
  canSend,
  draftOf,
  initialWorkbenchState,
  messagesFor,
  projectGroups,
  reduceWorkbench,
  type WorkbenchState,
} from '../src/state/workbench.ts'
import { replyChunks } from '../src/data/synthetic.ts'

const SESSIONS = [
  { id: 's-1', projectId: 'p-1', projectTitle: '交易研究', title: '每周策略复盘' },
  { id: 's-2', projectId: 'p-2', projectTitle: '教学工作', title: '本周备课安排' },
]

function loaded(): WorkbenchState {
  return reduceWorkbench(initialWorkbenchState, { type: 'sessionsLoaded', sessions: SESSIONS })
}

describe('independent selection', () => {
  it('keeps the session selection when a dashboard changes', () => {
    let state = loaded()
    state = reduceWorkbench(state, { type: 'sessionSelected', sessionId: 's-1' })
    state = reduceWorkbench(state, { type: 'dashboardSelected', dashboardId: 'portfolio' })
    expect(state.selectedSessionId).toBe('s-1')
    expect(state.selectedDashboardId).toBe('portfolio')
  })

  it('keeps the dashboard selection and draft when a session changes', () => {
    let state = loaded()
    state = reduceWorkbench(state, { type: 'sessionSelected', sessionId: 's-1' })
    state = reduceWorkbench(state, { type: 'dashboardSelected', dashboardId: 'calendar' })
    state = reduceWorkbench(state, { type: 'draftChanged', sessionId: 's-1', text: '草稿一' })
    state = reduceWorkbench(state, { type: 'sessionSelected', sessionId: 's-2' })
    expect(state.selectedDashboardId).toBe('calendar')
    expect(draftOf(state, 's-2')).toBe('')
    state = reduceWorkbench(state, { type: 'sessionSelected', sessionId: 's-1' })
    expect(draftOf(state, 's-1')).toBe('草稿一')
  })

  it('requires a visibly selected session before sending', () => {
    expect(canSend(loaded())).toBe(false)
    const selected = reduceWorkbench(loaded(), { type: 'sessionSelected', sessionId: 's-1' })
    expect(canSend(selected)).toBe(true)
  })
})

describe('stream routing', () => {
  it('delivers late chunks to their own session, not the current view', () => {
    let state = reduceWorkbench(loaded(), { type: 'sessionSelected', sessionId: 's-1' })
    state = reduceWorkbench(state, { type: 'messageSubmitted', sessionId: 's-1', messageId: 'm-1', text: '问题' })
    state = reduceWorkbench(state, { type: 'replyStarted', sessionId: 's-1', messageId: 'r-1' })
    // The user switches to s-2 before the reply completes.
    state = reduceWorkbench(state, { type: 'sessionSelected', sessionId: 's-2' })
    state = reduceWorkbench(state, { type: 'replyChunk', sessionId: 's-1', messageId: 'r-1', chunk: '答案' })
    expect(messagesFor(state, 's-2')).toEqual([])
    expect(messagesFor(state, 's-1')).toEqual([
      { id: 'm-1', role: 'user', text: '问题' },
      { id: 'r-1', role: 'assistant', text: '答案', streaming: true },
    ])
  })

  it('finishes the stream without changing other messages', () => {
    let state = reduceWorkbench(loaded(), { type: 'sessionSelected', sessionId: 's-1' })
    state = reduceWorkbench(state, { type: 'messageSubmitted', sessionId: 's-1', messageId: 'm-1', text: '问题' })
    state = reduceWorkbench(state, { type: 'replyStarted', sessionId: 's-1', messageId: 'r-1' })
    state = reduceWorkbench(state, { type: 'replyChunk', sessionId: 's-1', messageId: 'r-1', chunk: '部分' })
    state = reduceWorkbench(state, { type: 'replyFinished', sessionId: 's-1', messageId: 'r-1' })
    expect(messagesFor(state, 's-1')[1]).toEqual({ id: 'r-1', role: 'assistant', text: '部分', streaming: false })
  })

  it('ignores chunks for messages that never existed', () => {
    const state = reduceWorkbench(loaded(), { type: 'replyChunk', sessionId: 's-1', messageId: 'ghost', chunk: 'x' })
    expect(messagesFor(state, 's-1')).toEqual([])
  })
})

describe('the drawer grouping', () => {
  it('groups by project in first-seen order without inventing projects', () => {
    const groups = projectGroups(SESSIONS)
    expect(groups.map(group => group.projectTitle)).toEqual(['交易研究', '教学工作'])
    expect(groups[0]?.sessions.map(session => session.id)).toEqual(['s-1'])
  })
})

describe('the synthetic reply stream', () => {
  it('splits into ordered chunks that reassemble the reply', () => {
    const chunks = replyChunks('abcdef', 2)
    expect(chunks.join('')).toBe('abcdef')
    expect(chunks).toEqual(['ab', 'cd', 'ef'])
  })
})
