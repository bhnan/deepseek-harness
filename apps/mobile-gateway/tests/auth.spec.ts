/** Owner binding, token lifecycle, and the HTTP surface's auth behavior. */

import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { mobileLogin, startFakeDsh, startTestGateway, TEST_OWNER_OPENID } from './support.ts'
import { WeChatLoginError } from '../src/wechat.ts'

let dsh: Awaited<ReturnType<typeof startFakeDsh>>
let gateway: Awaited<ReturnType<typeof startTestGateway>>

beforeEach(async () => {
  dsh = await startFakeDsh('gw-user', 'gw-pass')
  gateway = await startTestGateway({ dshUrl: dsh.url })
})

afterEach(async () => {
  await gateway.close()
  await dsh.close()
})

describe('health and routing', () => {
  it('serves health without authentication', async () => {
    const response = await fetch(`${gateway.url}/mobile/v1/health`)
    expect(response.status).toBe(200)
    expect(await response.json()).toEqual({ ok: true })
  })

  it('answers 404 for unknown routes', async () => {
    const response = await fetch(`${gateway.url}/mobile/v1/nothing`)
    expect(response.status).toBe(404)
  })

  it('answers 405 for a wrong health method', async () => {
    const response = await fetch(`${gateway.url}/mobile/v1/health`, { method: 'POST' })
    expect(response.status).toBe(405)
  })
})

describe('wechat owner login', () => {
  it('rejects a non-owner openid without touching DSH', async () => {
    const response = await fetch(`${gateway.url}/mobile/v1/auth/wechat`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ code: 'someone-elses-code' }),
    })
    expect(response.status).toBe(401)
    expect((await response.json()).error.code).toBe('mobile/auth-rejected')
    expect(dsh.apiCalls).toHaveLength(0)
    expect(dsh.loginCount()).toBe(0)
  })

  it('rejects a malformed body with 400', async () => {
    const response = await fetch(`${gateway.url}/mobile/v1/auth/wechat`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ nocode: true }),
    })
    expect(response.status).toBe(400)
  })

  it('mints a working token for the configured owner', async () => {
    const login = await mobileLogin(gateway.url, 'good-code')
    expect(login.expiresAt).toBeGreaterThan(Date.now())
    const response = await fetch(`${gateway.url}/mobile/v1/auth/logout`, {
      method: 'POST',
      headers: { authorization: `Bearer ${login.token}` },
    })
    expect(response.status).toBe(200)
  })

  it('surfaces WeChat exchange failures as uniform rejections', async () => {
    await gateway.close()
    gateway = await startTestGateway({
      exchangeWeChatCode: async () => {
        throw new WeChatLoginError('mobile-gateway: WeChat rejected the login code (errcode 40029)')
      },
    })
    const response = await fetch(`${gateway.url}/mobile/v1/auth/wechat`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ code: 'broken' }),
    })
    expect(response.status).toBe(401)
    expect((await response.json()).error.code).toBe('mobile/auth-rejected')
  })
})

describe('token lifecycle', () => {
  it('rejects RPC without or with an unknown bearer token', async () => {
    const missing = await fetch(`${gateway.url}/mobile/v1/rpc/session/list`, { method: 'POST', body: '{}' })
    expect(missing.status).toBe(401)
    const unknown = await fetch(`${gateway.url}/mobile/v1/rpc/session/list`, {
      method: 'POST',
      headers: { authorization: 'Bearer deadbeef' },
      body: '{}',
    })
    expect(unknown.status).toBe(401)
    expect(dsh.apiCalls).toHaveLength(0)
  })

  it('expires tokens after the configured lifetime', async () => {
    let clock = 1_000_000
    await gateway.close()
    gateway = await startTestGateway({ dshUrl: dsh.url, now: () => clock })
    const login = await mobileLogin(gateway.url, 'good-code')
    clock += 60_000
    const live = await fetch(`${gateway.url}/mobile/v1/rpc/session/list`, {
      method: 'POST',
      headers: { authorization: `Bearer ${login.token}`, 'content-type': 'application/json' },
      body: JSON.stringify({ rpcId: 'ttl-1', args: {} }),
    })
    expect(live.status).toBe(200)
    clock += 100_000_000
    const expired = await fetch(`${gateway.url}/mobile/v1/rpc/session/list`, {
      method: 'POST',
      headers: { authorization: `Bearer ${login.token}`, 'content-type': 'application/json' },
      body: JSON.stringify({ rpcId: 'ttl-2', args: {} }),
    })
    expect(expired.status).toBe(401)
  })

  it('revokes a token on logout', async () => {
    const login = await mobileLogin(gateway.url, 'good-code')
    const headers = { authorization: `Bearer ${login.token}` }
    const logout = await fetch(`${gateway.url}/mobile/v1/auth/logout`, { method: 'POST', headers })
    expect(logout.status).toBe(200)
    const after = await fetch(`${gateway.url}/mobile/v1/rpc/session/list`, { method: 'POST', headers, body: '{}' })
    expect(after.status).toBe(401)
  })

  it('rejects binding to a different owner openid', async () => {
    await gateway.close()
    gateway = await startTestGateway({ ownerOpenId: 'o-the-real-owner' })
    const response = await fetch(`${gateway.url}/mobile/v1/auth/wechat`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ code: 'good-code' }),
    })
    expect(response.status).toBe(401)
    expect(gateway.config.ownerOpenId).not.toBe(TEST_OWNER_OPENID)
  })
})
