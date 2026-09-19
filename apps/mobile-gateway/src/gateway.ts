/** Mobile BFF HTTP surface: owner-bound login, token auth, and the allowlisted RPC proxy. */

import type { IncomingMessage, Server, ServerResponse } from 'node:http'
import { createServer } from 'node:http'
import { timingSafeEqual } from 'node:crypto'
import { attachMuxRelay } from './mux.ts'
import type { GatewayConfig } from './config.ts'
import { resolveRpcEndpoint, RPC_ALLOWLIST } from './allowlist.ts'
import type { AllowlistRejection } from './allowlist.ts'
import type { MobileTokenStore } from './tokens.ts'
import type { WeChatCodeExchanger } from './wechat.ts'
import { WeChatLoginError } from './wechat.ts'
import type { DshSessionClient } from './dsh-session.ts'
import type { DshRpcResultEnvelope } from './dsh-session.ts'
import { DshSessionError } from './dsh-session.ts'
import type { SessionDirectory } from './ownership.ts'
import { isJsonObject, type RpcArgs } from './json.ts'

/** Collaborators the HTTP layer needs; all transports are injectable for tests. */
export interface GatewayDeps {
  /** Validated deployment configuration. */
  readonly config: GatewayConfig
  /** Mobile bearer-token store. */
  readonly tokens: MobileTokenStore
  /** WeChat login-code exchanger. */
  readonly exchangeWeChatCode: WeChatCodeExchanger
  /** Authenticated DSH RPC client. */
  readonly dsh: DshSessionClient
  /** Owner-visible session directory used for per-session authorization. */
  readonly sessions: SessionDirectory
}

/** One structured mobile error reply. */
interface ErrorReply {
  readonly error: { readonly code: string; readonly message: string }
}

/** Fixed route prefixes served by this gateway. */
const HEALTH_PATH = '/mobile/v1/health'
const WECHAT_LOGIN_PATH = '/mobile/v1/auth/wechat'
const LOGOUT_PATH = '/mobile/v1/auth/logout'

/** Upper bound accepted for a client-minted rpcId string. */
const MAX_RPC_ID_LENGTH = 128

/**
 * Write one JSON reply and close the response.
 * @param res - response owned by the active request.
 * @param status - HTTP status to send.
 * @param body - JSON-serializable reply body.
 */
function writeJson(res: ServerResponse, status: number, body: unknown): void {
  res.writeHead(status, { 'content-type': 'application/json; charset=utf-8' })
  res.end(JSON.stringify(body))
}

/**
 * Write one structured error reply.
 * @param res - response owned by the active request.
 * @param status - HTTP status to send.
 * @param code - stable error code.
 * @param message - display-safe explanation.
 */
function writeError(res: ServerResponse, status: number, code: string, message: string): void {
  writeJson(res, status, { error: { code, message } } satisfies ErrorReply)
}

/**
 * Read one request body under a hard byte cap.
 * @param req - incoming request.
 * @param maxBytes - maximum accepted body size.
 * @returns the buffered body, or undefined when the cap was exceeded.
 */
async function readBody(req: IncomingMessage, maxBytes: number): Promise<Buffer | undefined> {
  const chunks: Buffer[] = []
  let received = 0
  for await (const chunk of req) {
    const buffer = chunk as Buffer
    received += buffer.byteLength
    if (received > maxBytes) return undefined
    chunks.push(buffer)
  }
  return Buffer.concat(chunks)
}

/**
 * Extract one bearer token from the Authorization header.
 * @param req - incoming request.
 * @returns the token value, or undefined when the header is absent or malformed.
 */
function bearerToken(req: IncomingMessage): string | undefined {
  const header = req.headers.authorization
  if (header === undefined || !header.startsWith('Bearer ')) return undefined
  const token = header.slice('Bearer '.length).trim()
  return token === '' ? undefined : token
}

/**
 * Create the gateway request handler.
 * @param deps - validated collaborators.
 * @returns an async handler owning one request/response pair to completion.
 */
export function createGatewayHandler(deps: GatewayDeps): (req: IncomingMessage, res: ServerResponse) => Promise<void> {
  const { tokens } = deps

  return async (req, res) => {
    const url = new URL(req.url ?? '/', 'http://mobile-gateway.internal')
    const pathname = url.pathname

    if (pathname === HEALTH_PATH) {
      if (req.method !== 'GET') { writeError(res, 405, 'mobile/method-not-allowed', 'use GET for health'); return }
      writeJson(res, 200, { ok: true })
      return
    }

    if (pathname === WECHAT_LOGIN_PATH) {
      if (deps.config.authMode !== 'wechat') { writeError(res, 404, 'mobile/not-found', 'WeChat login is not configured'); return }
      if (req.method !== 'POST') { writeError(res, 405, 'mobile/method-not-allowed', 'use POST to log in'); return }
      await handleWeChatLogin(deps, req, res)
      return
    }

    if (pathname === '/mobile/v1/auth/dev' && deps.config.authMode === 'development') {
      if (req.method !== 'POST') { writeError(res, 405, 'mobile/method-not-allowed', 'use POST'); return }
      const supplied = Buffer.from(bearerToken(req) ?? '')
      const expected = Buffer.from(deps.config.devSecret ?? '')
      if (supplied.length !== expected.length || !timingSafeEqual(supplied, expected) || Date.now() >= (deps.config.devExpiresAt ?? 0)) {
        writeError(res, 401, 'mobile/auth-rejected', 'development login rejected')
        return
      }
      const issued = tokens.mint(deps.config.devExpiresAt)
      writeJson(res, 200, { ...issued, tokenType: 'Bearer' })
      return
    }

    // Route existence is decided before authentication so unknown paths answer
    // 404 uniformly, with or without credentials.
    const endpoint = resolveRpcEndpoint(pathname)
    if (endpoint !== undefined) {
      if (req.method !== 'POST') { writeError(res, 405, 'mobile/method-not-allowed', 'use POST for RPC calls'); return }
      const rpcToken = bearerToken(req)
      if (rpcToken === undefined || !tokens.verify(rpcToken)) {
        writeError(res, 401, 'mobile/auth-required', 'login required')
        return
      }
      await handleRpc(deps, req, res, endpoint, rpcToken)
      return
    }

    if (pathname === LOGOUT_PATH) {
      if (req.method !== 'POST') { writeError(res, 405, 'mobile/method-not-allowed', 'use POST to log out'); return }
      const logoutToken = bearerToken(req)
      if (logoutToken === undefined || !tokens.verify(logoutToken)) {
        writeError(res, 401, 'mobile/auth-required', 'login required')
        return
      }
      tokens.revoke(logoutToken)
      writeJson(res, 200, { ok: true })
      return
    }

    writeError(res, 404, 'mobile/not-found', 'unknown route')
    return
  }
}

/**
 * Serve `POST /mobile/v1/auth/wechat`: exchange the login code, bind to the
 * single configured owner, and mint a mobile session token. Rejections are
 * uniform so the endpoint leaks neither which openids exist nor why a code failed.
 * @param deps - validated collaborators.
 * @param req - incoming request.
 * @param res - response to complete.
 */
async function handleWeChatLogin(deps: GatewayDeps, req: IncomingMessage, res: ServerResponse): Promise<void> {
  const raw = await readBody(req, deps.config.maxRequestBodyBytes)
  if (raw === undefined) { writeError(res, 413, 'mobile/body-too-large', 'request body exceeds the configured cap'); return }
  let parsed: unknown
  try {
    parsed = raw.length === 0 ? undefined : JSON.parse(raw.toString('utf8'))
  } catch {
    writeError(res, 400, 'mobile/invalid-json', 'body is not valid JSON')
    return
  }
  if (!isJsonObject(parsed) || typeof parsed.code !== 'string' || parsed.code === '') {
    writeError(res, 400, 'mobile/invalid-arguments', 'body must be {"code": string}')
    return
  }
  let openid: string
  try {
    const session = await deps.exchangeWeChatCode(parsed.code)
    openid = session.openid
  } catch (error) {
    if (error instanceof WeChatLoginError) {
      writeError(res, 401, 'mobile/auth-rejected', 'login rejected')
      return
    }
    throw error
  }
  if (openid !== deps.config.ownerOpenId) {
    writeError(res, 401, 'mobile/auth-rejected', 'login rejected')
    return
  }
  const issued = deps.tokens.mint()
  writeJson(res, 200, { token: issued.token, tokenType: 'Bearer', expiresAt: issued.expiresAt })
}

/**
 * Serve `POST /mobile/v1/rpc/<endpoint>`: allowlist, structural policy,
 * per-session ownership, then a verbatim relay of the DSH envelope.
 * @param deps - validated collaborators.
 * @param req - incoming request.
 * @param res - response to complete.
 * @param endpoint - allowlist key and DSH endpoint name.
 * @param token - the authenticated mobile token.
 */
async function handleRpc(
  deps: GatewayDeps,
  req: IncomingMessage,
  res: ServerResponse,
  endpoint: string,
  token: string,
): Promise<void> {
  const entry = RPC_ALLOWLIST[endpoint]
  if (entry === undefined) {
    writeError(res, 403, 'mobile/method-not-allowlisted', `endpoint ${endpoint} is not available to mobile clients`)
    return
  }
  const raw = await readBody(req, deps.config.maxRequestBodyBytes)
  if (raw === undefined) { writeError(res, 413, 'mobile/body-too-large', 'request body exceeds the configured cap'); return }
  let parsed: unknown
  try {
    parsed = JSON.parse(raw.toString('utf8'))
  } catch {
    writeError(res, 400, 'mobile/invalid-json', 'body is not valid JSON')
    return
  }
  if (!isJsonObject(parsed) || typeof parsed.rpcId !== 'string' || parsed.rpcId === '' || parsed.rpcId.length > MAX_RPC_ID_LENGTH) {
    writeError(res, 400, 'mobile/invalid-arguments', 'body must be {"rpcId": string, "args": object}')
    return
  }
  const args: RpcArgs = isJsonObject(parsed.args) ? parsed.args : {}

  const rejection: AllowlistRejection | undefined = entry.validateArgs?.(args)
  if (rejection !== undefined) {
    writeError(res, 403, rejection.code, rejection.message)
    return
  }
  for (const required of entry.requiredVisibleSessionIds(args)) {
    if (typeof required !== 'string' || required === '') {
      writeError(res, 400, 'mobile/invalid-arguments', 'sessionId is missing or malformed')
      return
    }
    const visible = await deps.sessions.visibleSessionIds()
    if (!visible.has(required)) {
      writeError(res, 403, 'mobile/session-forbidden', 'session is not available to this account')
      return
    }
  }

  let envelope: DshRpcResultEnvelope
  try {
    envelope = await deps.dsh.callRpc(endpoint, parsed.rpcId, args)
  } catch (error) {
    if (error instanceof DshSessionError) {
      writeError(res, 502, 'mobile/dsh-unreachable', error.message)
      return
    }
    throw error
  }
  if (endpoint === 'session/create') deps.sessions.invalidate()
  // The token was verified above; touch it so logout during an in-flight call still terminates it.
  if (!deps.tokens.verify(token)) { writeError(res, 401, 'mobile/auth-required', 'login required'); return }
  writeJson(res, 200, envelope)
}

/**
 * Create the gateway HTTP server.
 * @param deps - validated collaborators.
 * @returns an unlistened server the caller owns.
 */
export function createGatewayServer(deps: GatewayDeps): Server {
  const handler = createGatewayHandler(deps)
  const server = createServer((req, res) => {
    handler(req, res).catch((error: unknown) => {
      // Last-resort guard: unexpected failures answer 500 without leaking internals.
      writeError(res, 500, 'mobile/internal', 'internal error')
      req.destroy()
      console.error('mobile-gateway: request failed', error instanceof Error ? error.name : 'unknown')
    })
  })
  attachMuxRelay(server, deps)
  return server
}
