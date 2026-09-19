/** Shared fake DSH server and gateway bootstrapping for gateway tests. */

import type { Server } from 'node:http'
import { createServer } from 'node:http'
import { resolveGatewayConfig, type GatewayConfig } from '../src/config.ts'
import { MobileTokenStore } from '../src/tokens.ts'
import { DshSessionClient } from '../src/dsh-session.ts'
import { SessionDirectory } from '../src/ownership.ts'
import { createGatewayServer, type GatewayDeps } from '../src/gateway.ts'
import type { WeChatCodeExchanger } from '../src/wechat.ts'
import { WebSocketServer } from 'ws'

/** Owner openid used across gateway tests. */
export const TEST_OWNER_OPENID = 'o-owner-fixed'

/** Mutable behavior knobs the tests flip per case. */
export interface FakeDshState {
  /** Cookie epoch the /api carrier currently accepts: `dshsid=test-<epoch>`. */
  cookieEpoch: number
  /** Sessions reported visible by `session/list`. */
  visibleSessions: readonly string[]
  /** Static reply payload for `session/list`. */
  listValue: unknown
}

/** Recorded /api traffic for assertions. */
export interface RecordedApiCall {
  /** Endpoint below `/api`, for example `session/prompt`. */
  readonly endpoint: string
  /** Cookie header exactly as received. */
  readonly cookie: string | undefined
  /** Decoded client-request envelope. */
  readonly envelope: { readonly type: string; readonly rpcId: string; readonly method: string; readonly payload: unknown }
}

/** One running fake DSH instance. */
export interface FakeDsh {
  /** Origin to point the gateway at. */
  readonly url: string
  /** Shared behavior knobs. */
  readonly state: FakeDshState
  /** Recorded /api calls. */
  readonly apiCalls: readonly RecordedApiCall[]
  /** Number of completed password-login exchanges. */
  loginCount(): number
  /** Make the next configured RPC reply fail inside the DSH envelope. */
  failNextRpc(code: string): void
  /** Close the server. */
  close(): Promise<void>
}

/**
 * Read one request body to a Buffer.
 * @param req - incoming request.
 * @returns the complete body.
 */
async function readAll(req: import('node:http').IncomingMessage): Promise<Buffer> {
  const chunks: Buffer[] = []
  for await (const chunk of req) chunks.push(chunk as Buffer)
  return Buffer.concat(chunks)
}

/**
 * Start a fake DSH web service implementing the two endpoints the gateway uses.
 * @param username - expected login username.
 * @param password - expected login password.
 * @returns the running fake.
 */
export async function startFakeDsh(username: string, password: string): Promise<FakeDsh> {
  const state: FakeDshState = { cookieEpoch: 0, visibleSessions: ['sess-a', 'sess-b'], listValue: undefined }
  const apiCalls: RecordedApiCall[] = []
  let logins = 0
  let failingRpc: string | undefined

  const server: Server = createServer(async (req, res) => {
    if (req.url === '/auth/login' && req.method === 'POST') {
      const body = new URLSearchParams((await readAll(req)).toString('utf8'))
      logins += 1
      if (body.get('username') === username && body.get('password') === password) {
        state.cookieEpoch = logins
        res.writeHead(303, { 'set-cookie': `dshsid=test-${logins}; Path=/; Max-Age=1800; HttpOnly`, location: '/' })
        res.end()
      } else {
        res.writeHead(401)
        res.end()
      }
      return
    }
    if (req.url?.startsWith('/api/')) {
      const endpoint = req.url.slice('/api/'.length)
      const envelope = JSON.parse((await readAll(req)).toString('utf8')) as RecordedApiCall['envelope']
      const parameter = endpoint === 'session/list' ? '_request' : 'request'
      const payload = envelope.payload as { args?: Record<string, unknown> }
      if (!payload?.args || !(parameter in payload.args)) {
        res.writeHead(400); res.end('invalid RPC arguments'); return
      }
      apiCalls.push({ endpoint, cookie: req.headers.cookie, envelope })
      if (req.headers.cookie !== `dshsid=test-${state.cookieEpoch}`) {
        res.writeHead(401)
        res.end()
        return
      }
      if (failingRpc === endpoint) {
        failingRpc = undefined
        res.writeHead(200, { 'content-type': 'application/json' })
        res.end(JSON.stringify({ type: 'server-response', rpcId: envelope.rpcId, result: { ok: false, error: { code: 'session/conflict', message: 'conflict', details: {} } } }))
        return
      }
      const value = endpoint === 'session/list'
        ? (state.listValue ?? { items: state.visibleSessions.map(sessionId => ({ sessionId })) })
        : { accepted: true }
      res.writeHead(200, { 'content-type': 'application/json' })
      res.end(JSON.stringify({ type: 'server-response', rpcId: envelope.rpcId, result: { ok: true, value } }))
      return
    }
    res.writeHead(404)
    res.end()
  })

  const streams = new WebSocketServer({ noServer: true })
  server.on('upgrade', (req, socket, head) => {
    if (req.url !== '/api/remote.mux' || req.headers.cookie !== `dshsid=test-${state.cookieEpoch}`) {
      socket.end('HTTP/1.1 401 Unauthorized\r\n\r\n'); return
    }
    streams.handleUpgrade(req, socket, head, (ws) => {
      ws.on('message', (data) => {
        const frame = JSON.parse(data.toString()) as { type: string; streamId: string; endpoint: string }
        if (frame.type !== 'open') return
        ws.send(JSON.stringify({ type: 'item', streamId: frame.streamId, value: { type: 'snapshot', endpoint: frame.endpoint } }))
        ws.send(JSON.stringify({ type: 'item', streamId: frame.streamId, value: { type: 'assistant-stream', text: 'hello' } }))
      })
    })
  })
  server.on('close', () => { streams.close() })

  await new Promise<void>(resolve => server.listen(0, '127.0.0.1', resolve))
  const address = server.address()
  if (address === null || typeof address !== 'object') throw new Error('fake dsh failed to bind')
  return {
    url: `http://127.0.0.1:${address.port}`,
    state,
    apiCalls,
    loginCount: () => logins,
    failNextRpc: (code) => {
      failingRpc = code
    },
    close: () => new Promise((resolve, reject) => server.close(error => (error === undefined ? resolve() : reject(error)))),
  }
}

/** One running gateway test instance. */
export interface TestGateway {
  /** Origin of the listening gateway. */
  readonly url: string
  /** Token store for direct token manipulation. */
  readonly tokens: MobileTokenStore
  /** Resolved (test) configuration. */
  readonly config: GatewayConfig
  /** Close the server. */
  close(): Promise<void>
}

/**
 * Boot the real gateway against injectable collaborators.
 * @param overrides - partial dependency overrides merged over test defaults.
 * @returns the running gateway bound to an ephemeral port.
 */
export async function startTestGateway(overrides?: {
  ownerOpenId?: string
  exchangeWeChatCode?: WeChatCodeExchanger
  dshUrl?: string
  now?: () => number
  env?: Record<string, string>
}): Promise<TestGateway> {
  const config = resolveGatewayConfig({
    MOBILE_GATEWAY_DSH_BASE_URL: overrides?.dshUrl ?? 'http://127.0.0.1:1',
    MOBILE_GATEWAY_DSH_USERNAME: 'gw-user',
    MOBILE_GATEWAY_DSH_PASSWORD: 'gw-pass',
    MOBILE_GATEWAY_WECHAT_APPID: 'wx-app',
    MOBILE_GATEWAY_WECHAT_APPSECRET: 'wx-secret',
    MOBILE_GATEWAY_OWNER_OPENID: overrides?.ownerOpenId ?? TEST_OWNER_OPENID,
    ...overrides?.env,
  })
  const tokens = new MobileTokenStore(config.sessionTtlMs, overrides?.now)
  const dsh = new DshSessionClient({
    baseUrl: config.dshBaseUrl,
    username: config.dshUsername,
    password: config.dshPassword,
    fetchImpl: (input, init) => globalThis.fetch(input, init),
    ...(overrides?.now === undefined ? {} : { now: overrides.now }),
  })
  const sessions = new SessionDirectory(dsh, overrides?.now === undefined ? {} : { now: overrides.now })
  const exchangeWeChatCode: WeChatCodeExchanger = overrides?.exchangeWeChatCode
    ?? (async code => (code === 'good-code' ? { openid: TEST_OWNER_OPENID } : { openid: 'o-someone-else' }))
  const deps: GatewayDeps = { config, tokens, exchangeWeChatCode, dsh, sessions }
  const server = createGatewayServer(deps)
  await new Promise<void>(resolve => server.listen(0, '127.0.0.1', resolve))
  const address = server.address()
  if (address === null || typeof address !== 'object') throw new Error('gateway failed to bind')
  return {
    url: `http://127.0.0.1:${address.port}`,
    tokens,
    config,
    close: () => new Promise((resolve, reject) => server.close(error => (error === undefined ? resolve() : reject(error)))),
  }
}

/**
 * Exchange a login code for a mobile token through the HTTP surface.
 * @param baseUrl - gateway origin.
 * @param code - WeChat login code the injected exchanger understands.
 * @returns the issued token payload.
 */
export async function mobileLogin(baseUrl: string, code: string): Promise<{ token: string; expiresAt: number }> {
  const response = await fetch(`${baseUrl}/mobile/v1/auth/wechat`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ code }),
  })
  if (!response.ok) throw new Error(`login failed: HTTP ${response.status}`)
  return await response.json() as { token: string; expiresAt: number }
}
