/** Workbench state machine: independent dashboard/session selection, per-session drafts, and streamed history. */

/** The three bottom-tab dashboards; selection never changes the message destination. */
export type DashboardId = 'trading' | 'calendar' | 'portfolio'

/** One real-or-synthetic DSH session as the drawer renders it. */
export interface WorkbenchSession {
  /** DSH session id; titles never identify a session. */
  readonly id: string
  /** Owning project (Workspace) id. */
  readonly projectId: string
  /** Display name of the owning project. */
  readonly projectTitle: string
  /** Session title from the server. */
  readonly title: string
}

/** One chat message rendered in the expanded conversation. */
export interface ChatMessage {
  readonly id: string
  readonly role: 'user' | 'assistant'
  readonly text: string
  /** True while an assistant reply is still receiving stream chunks. */
  readonly streaming?: boolean
}

/** Full client state; every conversation fact is keyed by session id. */
export interface WorkbenchState {
  readonly sessions: readonly WorkbenchSession[]
  readonly selectedSessionId: string | undefined
  readonly selectedDashboardId: DashboardId
  /** Unsent draft text per session id; switching sessions never mixes drafts. */
  readonly drafts: Readonly<Record<string, string>>
  /** Persisted-and-streaming history per session id; late chunks land in their own bucket. */
  readonly messagesBySession: Readonly<Record<string, readonly ChatMessage[]>>
}

/** Initial state with nothing selected: the first launch prompts for a session before sending. */
export const initialWorkbenchState: WorkbenchState = {
  sessions: [],
  selectedSessionId: undefined,
  selectedDashboardId: 'trading',
  drafts: {},
  messagesBySession: {},
}

/** All state transitions the workbench UI can request. */
export type WorkbenchAction =
  | { readonly type: 'sessionsLoaded'; readonly sessions: readonly WorkbenchSession[] }
  | { readonly type: 'sessionCreated'; readonly session: WorkbenchSession }
  | { readonly type: 'sessionSelected'; readonly sessionId: string }
  | { readonly type: 'dashboardSelected'; readonly dashboardId: DashboardId }
  | { readonly type: 'draftChanged'; readonly sessionId: string; readonly text: string }
  | { readonly type: 'messageSubmitted'; readonly sessionId: string; readonly messageId: string; readonly text: string }
  | { readonly type: 'replyStarted'; readonly sessionId: string; readonly messageId: string }
  | { readonly type: 'replyChunk'; readonly sessionId: string; readonly messageId: string; readonly chunk: string }
  | { readonly type: 'replyFinished'; readonly sessionId: string; readonly messageId: string }

/**
 * Apply one action; pure and framework-free so the invariants are unit-testable.
 * @param state - current state.
 * @param action - requested transition.
 * @returns the next state.
 */
export function reduceWorkbench(state: WorkbenchState, action: WorkbenchAction): WorkbenchState {
  switch (action.type) {
    case 'sessionsLoaded':
      // Loading never invents a selection: the drawer shows the real set first.
      return { ...state, sessions: action.sessions }
    case 'sessionCreated':
      return {
        ...state,
        sessions: [...state.sessions, action.session],
        selectedSessionId: action.session.id,
      }
    case 'sessionSelected':
      return { ...state, selectedSessionId: action.sessionId }
    case 'dashboardSelected':
      // Dashboard selection must not touch the session selection or drafts.
      return { ...state, selectedDashboardId: action.dashboardId }
    case 'draftChanged':
      return { ...state, drafts: { ...state.drafts, [action.sessionId]: action.text } }
    case 'messageSubmitted':
      return withMessages(state, action.sessionId, messages => [
        ...messages,
        { id: action.messageId, role: 'user', text: action.text },
      ])
    case 'replyStarted':
      return withMessages(state, action.sessionId, messages => [
        ...messages,
        { id: action.messageId, role: 'assistant', text: '', streaming: true },
      ])
    case 'replyChunk':
      return withMessageText(state, action.sessionId, action.messageId, text => text + action.chunk)
    case 'replyFinished':
      return withMessage(state, action.sessionId, action.messageId, message => ({ ...message, streaming: false }))
  }
}

/** Read one session's messages, defaulting to empty. */
function messagesOf(state: WorkbenchState, sessionId: string): readonly ChatMessage[] {
  return state.messagesBySession[sessionId] ?? []
}

/** Replace one session's message list. */
function withMessages(
  state: WorkbenchState,
  sessionId: string,
  edit: (messages: readonly ChatMessage[]) => readonly ChatMessage[],
): WorkbenchState {
  return { ...state, messagesBySession: { ...state.messagesBySession, [sessionId]: edit(messagesOf(state, sessionId)) } }
}

/** Map one message's text. */
function withMessageText(
  state: WorkbenchState,
  sessionId: string,
  messageId: string,
  edit: (text: string) => string,
): WorkbenchState {
  return withMessage(state, sessionId, messageId, message => ({ ...message, text: edit(message.text) }))
}

/** Map one message if it exists in the named session; unknown pairs are ignored, not invented. */
function withMessage(
  state: WorkbenchState,
  sessionId: string,
  messageId: string,
  edit: (message: ChatMessage) => ChatMessage,
): WorkbenchState {
  return withMessages(state, sessionId, messages =>
    messages.some(message => message.id === messageId)
      ? messages.map(message => (message.id === messageId ? edit(message) : message))
      : messages,
  )
}

/** Read the draft of one session, defaulting to empty. */
export function draftOf(state: WorkbenchState, sessionId: string | undefined): string {
  if (sessionId === undefined) return ''
  return state.drafts[sessionId] ?? ''
}

/** Read one session's messages, defaulting to empty. */
export function messagesFor(state: WorkbenchState, sessionId: string | undefined): readonly ChatMessage[] {
  if (sessionId === undefined) return []
  return state.messagesBySession[sessionId] ?? []
}

/** Group sessions by project for the drawer; projects appear in first-seen order. */
export function projectGroups(
  sessions: readonly WorkbenchSession[],
): readonly { readonly projectId: string; readonly projectTitle: string; readonly sessions: readonly WorkbenchSession[] }[] {
  const groups: { projectId: string; projectTitle: string; sessions: WorkbenchSession[] }[] = []
  for (const session of sessions) {
    const existing = groups.find(group => group.projectId === session.projectId)
    if (existing === undefined) {
      groups.push({ projectId: session.projectId, projectTitle: session.projectTitle, sessions: [session] })
    } else {
      existing.sessions.push(session)
    }
  }
  return groups
}

/** Whether the composer may send: a visibly selected session is required. */
export function canSend(state: WorkbenchState): boolean {
  return state.selectedSessionId !== undefined
}
