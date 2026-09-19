/** Real WebSocket transport tests for the mobile relay and development login. */
import { afterEach, beforeEach, expect, it } from 'vitest'
import WebSocket from 'ws'
import { startFakeDsh, startTestGateway, mobileLogin } from './support.ts'
import { resolveGatewayConfig } from '../src/config.ts'

let dsh: Awaited<ReturnType<typeof startFakeDsh>>
let gateway: Awaited<ReturnType<typeof startTestGateway>>
const sockets: WebSocket[] = []
beforeEach(async () => {
  dsh = await startFakeDsh('gw-user', 'gw-pass')
  gateway = await startTestGateway({ dshUrl: dsh.url })
})
afterEach(async () => {
  for (const socket of sockets.splice(0)) socket.terminate()
  await gateway.close()
  await dsh.close()
})

async function connect(token: string): Promise<WebSocket> {
  const ws = new WebSocket(gateway.url.replace('http:', 'ws:') + '/mobile/v1/remote.mux', { headers: { authorization: `Bearer ${token}` } })
  sockets.push(ws)
  await new Promise<void>((resolve, reject) => { ws.once('open', resolve); ws.once('error', reject) })
  return ws
}

it('relays snapshot and incremental frames with server-held DSH authentication', async () => {
  const { token } = await mobileLogin(gateway.url, 'good-code')
  const ws = await connect(token)
  const frames: unknown[] = []
  const done = new Promise<void>(resolve => ws.on('message', (data) => { frames.push(JSON.parse((data as Buffer).toString('utf8'))); if (frames.length === 2) resolve() }))
  ws.send(JSON.stringify({ type: 'open', streamId: 's1', endpoint: 'session/follow', payload: { args: { request: { address: { kind: 'session', sessionId: 'sess-a' }, assistantStream: true } } } }))
  await done
  expect(frames).toEqual([
    { type: 'item', streamId: 's1', value: { type: 'snapshot', endpoint: 'session/follow' } },
    { type: 'item', streamId: 's1', value: { type: 'assistant-stream', text: 'hello' } },
  ])
})

it('rejects invisible sessions and unlisted stream methods', async () => {
  const { token } = await mobileLogin(gateway.url, 'good-code')
  const ws = await connect(token)
  for (const [endpoint, id, code] of [['session/follow', 'x', 'mobile/session-forbidden'], ['workspace/delete', 'y', 'mobile/method-not-allowlisted']]) {
    const reply = new Promise<string>(resolve => ws.once('message', (data) =>{  resolve((data as Buffer).toString('utf8')) }))
    ws.send(JSON.stringify({ type: 'open', streamId: id, endpoint, payload: { args: { request: { address: { kind: 'session', sessionId: 'private' } } } } }))
    expect(await reply).toContain(code)
  }
})

it('closes an existing socket after logout revokes its token', async () => {
  const { token } = await mobileLogin(gateway.url, 'good-code')
  const ws = await connect(token)
  const closed = new Promise<void>(resolve => ws.once('close', () =>{  resolve() }))
  gateway.tokens.revoke(token)
  await closed
})

it('rejects a WebSocket upgrade without a valid token', async () => {
  await expect(connect('invalid')).rejects.toThrow('401')
})

it('refreshes an invalidated DSH cookie once during a mux reconnect', async () => {
  const { token } = await mobileLogin(gateway.url, 'good-code')
  const first = await connect(token)
  const received = new Promise<void>(resolve => first.once('message', () =>{  resolve() }))
  first.send(JSON.stringify({ type: 'open', streamId: 'a', endpoint: 'workspace/follow', payload: { args: {} } }))
  await received
  first.terminate()
  dsh.state.cookieEpoch += 1
  const second = await connect(token)
  const next = new Promise<void>(resolve => second.once('message', () =>{  resolve() }))
  second.send(JSON.stringify({ type: 'open', streamId: 'b', endpoint: 'workspace/follow', payload: { args: {} } }))
  await next
  expect(dsh.loginCount()).toBe(2)
})

it('development login requires its secret and does not accept WeChat codes', async () => {
  await gateway.close()
  const secret = 'test-secret-'.repeat(4)
  const expiresAt = Date.now() + 60_000
  gateway = await startTestGateway({ dshUrl: dsh.url, env: {
    NODE_ENV: 'development', MOBILE_GATEWAY_AUTH_MODE: 'development',
    MOBILE_GATEWAY_DEV_SECRET: secret, MOBILE_GATEWAY_DEV_EXPIRES_AT: new Date(expiresAt).toISOString(),
  } })
  expect((await fetch(gateway.url + '/mobile/v1/auth/dev', { method: 'POST' })).status).toBe(401)
  const good = await fetch(gateway.url + '/mobile/v1/auth/dev', { method: 'POST', headers: { authorization: `Bearer ${secret}` } })
  const result = await good.json() as { token: string; expiresAt: number }
  expect(good.status).toBe(200)
  expect(result.expiresAt).toBe(expiresAt)
  expect(gateway.tokens.verify(result.token)).toBe(true)
  expect((await fetch(gateway.url + '/mobile/v1/auth/wechat', { method: 'POST' })).status).toBe(404)
})

it('refuses development authentication in production or on public listeners', () => {
  const env = { MOBILE_GATEWAY_AUTH_MODE: 'development', NODE_ENV: 'production' }
  expect(() => resolveGatewayConfig(env)).toThrow('loopback')
  expect(() => resolveGatewayConfig({ ...env, NODE_ENV: 'development', MOBILE_GATEWAY_HOST: '0.0.0.0' })).toThrow('loopback')
})
