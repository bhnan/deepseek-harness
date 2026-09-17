/** Allowlist enforcement, per-session ownership, DSH cookie lifecycle, and envelope relay. */

import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { mobileLogin, startFakeDsh, startTestGateway, type FakeDsh } from './support.ts'

let dsh: FakeDsh
let gateway: Awaited<ReturnType<typeof startTestGateway>>
let token: string

beforeEach(async () => {
  dsh = await startFakeDsh('gw-user', 'gw-pass')
  gateway = await startTestGateway({ dshUrl: dsh.url })
  token = (await mobileLogin(gateway.url, 'good-code')).token
})

afterEach(async () => {
  await gateway.close()
  await dsh.close()
})

/** POST one RPC call through the gateway. */
function rpc(endpoint: string, body: unknown, headers: Record<string, string> = { authorization: `Bearer ${token}` }): Promise<Response> {
  return fetch(`${gateway.url}/mobile/v1/rpc/${endpoint}`, {
    method: 'POST',
    headers: { 'content-type': 'application/json', ...headers },
    body: JSON.stringify(body),
  })
}

describe('the RPC allowlist', () => {
  it('forwards allowlisted calls as client-request envelopes with the login cookie', async () => {
    const response = await rpc('session/list', { rpcId: 'rpc-1', args: {} })
    expect(response.status).toBe(200)
    const relayed = await response.json()
    expect(relayed.type).toBe('server-response')
    expect(relayed.rpcId).toBe('rpc-1')
    expect(relayed.result.ok).toBe(true)
    expect(dsh.apiCalls).toHaveLength(1)
    const call = dsh.apiCalls[0]
    expect(call?.endpoint).toBe('session/list')
    expect(call?.cookie).toMatch(/^dshsid=test-1\b/)
    expect(call?.envelope.method).toBe('session/list')
    expect(call?.envelope.rpcId).toBe('rpc-1')
  })

  it('rejects non-allowlisted endpoints before any DSH traffic', async () => {
    const response = await rpc('session%2FopenWorkspacePath', { rpcId: 'rpc-2', args: { path: '/etc' } })
    expect(response.status).toBe(403)
    expect((await response.json()).error.code).toBe('mobile/method-not-allowlisted')
    expect(dsh.apiCalls).toHaveLength(0)
    expect(dsh.loginCount()).toBe(0)
  })

  it('rejects nested or empty endpoint paths', async () => {
    const response = await rpc('', { rpcId: 'rpc-3', args: {} })
    expect(response.status).toBe(404)
  })

  it('relays DSH envelope failures verbatim', async () => {
    dsh.failNextRpc('session/list')
    const response = await rpc('session/list', { rpcId: 'rpc-4', args: {} })
    expect(response.status).toBe(200)
    const relayed = await response.json()
    expect(relayed.result.ok).toBe(false)
    expect(relayed.result.error.code).toBe('session/conflict')
  })
})

describe('per-session ownership', () => {
  it('rejects prompts to sessions outside the visible list', async () => {
    const response = await rpc('session/prompt', {
      rpcId: 'rpc-5',
      args: { requestId: 'req-1', sessionId: 'sess-invisible', mode: 'queue', content: [] },
    })
    expect(response.status).toBe(403)
    expect((await response.json()).error.code).toBe('mobile/session-forbidden')
    expect(dsh.apiCalls.map(call => call.endpoint)).toEqual(['session/list'])
  })

  it('forwards prompts to visible sessions', async () => {
    const response = await rpc('session/prompt', {
      rpcId: 'rpc-6',
      args: { requestId: 'req-2', sessionId: 'sess-a', mode: 'queue', content: [{ type: 'text', text: 'hello' }] },
    })
    expect(response.status).toBe(200)
    expect((await response.json()).result.ok).toBe(true)
    expect(dsh.apiCalls.map(call => call.endpoint)).toEqual(['session/list', 'session/prompt'])
  })

  it('cancels and pages only visible sessions, including subagent parents', async () => {
    const cancel = await rpc('session/cancel', { rpcId: 'rpc-7', args: { sessionId: 'sess-b' } })
    expect(cancel.status).toBe(200)
    const page = await rpc('session/page', {
      rpcId: 'rpc-8',
      args: { address: { kind: 'subagent', parentSessionId: 'sess-a', childSessionId: 'child-x', mode: 'one-shot' }, throughSeq: 0 },
    })
    expect(page.status).toBe(200)
    const blocked = await rpc('session/page', {
      rpcId: 'rpc-9',
      args: { address: { kind: 'session', sessionId: 'sess-invisible' }, throughSeq: 0 },
    })
    expect(blocked.status).toBe(403)
  })

  it('answers 400 for malformed session references', async () => {
    const response = await rpc('session/cancel', { rpcId: 'rpc-10', args: {} })
    expect(response.status).toBe(400)
  })
})

describe('session/create policy', () => {
  it('never accepts filesystem paths', async () => {
    const response = await rpc('session/create', { rpcId: 'rpc-11', args: { cwd: '/root/projects' } })
    expect(response.status).toBe(403)
    expect((await response.json()).error.code).toBe('mobile/cwd-forbidden')
  })

  it('requires a workspaceId', async () => {
    const response = await rpc('session/create', { rpcId: 'rpc-12', args: {} })
    expect(response.status).toBe(403)
    expect((await response.json()).error.code).toBe('mobile/workspace-required')
  })

  it('forwards a workspace creation and authorizes the new session immediately', async () => {
    const created = await rpc('session/create', { rpcId: 'rpc-13', args: { workspaceId: 'ws-1' } })
    expect(created.status).toBe(200)
    dsh.state.visibleSessions = [...dsh.state.visibleSessions, 'sess-new']
    const prompt = await rpc('session/prompt', {
      rpcId: 'rpc-14',
      args: { requestId: 'req-3', sessionId: 'sess-new', mode: 'queue', content: [] },
    })
    expect(prompt.status).toBe(200)
  })

  it('checks an explicit adoption id against the visible list', async () => {
    const response = await rpc('session/create', { rpcId: 'rpc-15', args: { workspaceId: 'ws-1', sessionId: 'sess-invisible' } })
    expect(response.status).toBe(403)
  })
})

describe('DSH cookie lifecycle', () => {
  it('re-logs in once when DSH invalidates the cookie and retries', async () => {
    const first = await rpc('session/list', { rpcId: 'rpc-16', args: {} })
    expect(first.status).toBe(200)
    expect(dsh.loginCount()).toBe(1)
    // The server-side session dies: the old cookie epoch no longer verifies.
    dsh.state.cookieEpoch = 999
    const retried = await rpc('session/list', { rpcId: 'rpc-17', args: {} })
    expect(retried.status).toBe(200)
    expect(dsh.loginCount()).toBe(2)
    // Three recorded calls: the successful original, its rejected retry with
    // the stale cookie, and the successful retry carrying the fresh cookie.
    const listCalls = dsh.apiCalls.filter(call => call.endpoint === 'session/list')
    expect(listCalls).toHaveLength(3)
    expect(listCalls[2]?.cookie).toBe('dshsid=test-2')
  })
})

describe('request hygiene', () => {
  it('answers 400 for non-JSON bodies', async () => {
    const response = await fetch(`${gateway.url}/mobile/v1/rpc/session/list`, {
      method: 'POST',
      headers: { 'content-type': 'application/json', authorization: `Bearer ${token}` },
      body: 'not json',
    })
    expect(response.status).toBe(400)
  })

  it('answers 400 for a missing rpcId', async () => {
    const response = await rpc('session/list', { args: {} })
    expect(response.status).toBe(400)
  })

  it('answers 413 over the configured body cap', async () => {
    const response = await rpc('session/list', { rpcId: 'rpc-18', args: { blob: 'x'.repeat(2 * 1024 * 1024) } })
    expect(response.status).toBe(413)
  })
})
