/** Gateway HTTP client for the Mini Program: login, token storage, and authenticated RPC calls. */

import Taro from '@tarojs/taro'

/** The configured gateway origin; simulator uses loopback, device uses the deployed HTTPS origin. */
const GATEWAY_BASE_URL = 'http://127.0.0.1:3090'

/** Stored mobile session. */
export interface MobileSession {
  readonly token: string
  readonly expiresAt: number
}

const STORAGE_KEY = 'mobile-session'

/**
 * Read the stored session, if any.
 * @returns the stored session or undefined.
 */
export function loadSession(): MobileSession | undefined {
  try {
    const raw = Taro.getStorageSync<MobileSession>(STORAGE_KEY)
    if (raw && typeof raw.token === 'string' && typeof raw.expiresAt === 'number') return raw
  } catch {
    // Storage unavailable (first launch); treat as logged out.
  }
  return undefined
}

/**
 * Persist one session.
 * @param session - token and expiry from the gateway.
 */
export function storeSession(session: MobileSession): void {
  Taro.setStorageSync(STORAGE_KEY, session)
}

/**
 * Drop the stored session (logout).
 */
export function clearSession(): void {
  try {
    Taro.removeStorageSync(STORAGE_KEY)
  } catch {
    // Nothing to clear.
  }
}

/**
 * Exchange a wx.login code for a gateway session.
 * @param code - one-time code from wx.login.
 * @returns the stored session shape returned by the gateway.
 */
export async function loginWithCode(code: string): Promise<MobileSession> {
  const response = await Taro.request({
    url: `${GATEWAY_BASE_URL}/mobile/v1/auth/wechat`,
    method: 'POST',
    data: { code },
    header: { 'content-type': 'application/json' },
  })
  if (response.statusCode !== 200) {
    const detail = response.data && typeof response.data === 'object' && 'error' in response.data
      ? (response.data as { error: { code: string } }).error.code
      : `HTTP ${response.statusCode}`
    throw new Error(`登录被拒绝(${detail})`)
  }
  const session = response.data as MobileSession
  storeSession(session)
  return session
}

/** One allowlisted DSH RPC relay reply. */
export interface RpcEnvelope {
  readonly rpcId: string
  readonly result:
    | { readonly ok: true; readonly value: unknown }
    | { readonly ok: false; readonly error: { readonly code: string; readonly message: string } }
}

/**
 * Call one allowlisted RPC through the gateway.
 * @param endpoint - endpoint below the mobile RPC route, for example `session/list`.
 * @param args - DSH request payload.
 * @returns the relayed envelope with ok/error semantics preserved.
 */
export async function callRpc(endpoint: string, args: Record<string, unknown>): Promise<RpcEnvelope> {
  const session = loadSession()
  if (session === undefined) throw new Error('未登录')
  const rpcId = `mp-${Date.now()}-${Math.floor(Math.random() * 1e6)}`
  const response = await Taro.request({
    url: `${GATEWAY_BASE_URL}/mobile/v1/rpc/${endpoint}`,
    method: 'POST',
    data: { rpcId, args },
    header: { 'content-type': 'application/json', authorization: `Bearer ${session.token}` },
  })
  if (response.statusCode === 401) throw new Error('登录已过期,请重新登录')
  if (response.statusCode !== 200) throw new Error(`网关错误 HTTP ${response.statusCode}`)
  return response.data as RpcEnvelope
}
