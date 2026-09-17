/** WeChat code2session exchange; the app secret never leaves this process. */

/** Identity facts the gateway needs from a WeChat login. */
export interface WeChatCodeSession {
  /** Stable WeChat user identifier compared against the configured owner. */
  readonly openid: string
}

/** Transport-independent WeChat login exchange. */
export type WeChatCodeExchanger = (code: string) => Promise<WeChatCodeSession>

/** Raised when WeChat rejects the login code or returns an unusable reply. */
export class WeChatLoginError extends Error {}

/** WeChat jscode2session endpoint; fixed external service contract. */
const WECHAT_JSCODE2SESSION_URL = 'https://api.weixin.qq.com/sns/jscode2session'

/**
 * Build the production code exchanger against the WeChat API.
 * The exchanged session_key is dropped immediately: the BFF authenticates by
 * openid ownership and never derives anything else from the WeChat session.
 * @param appId - Mini Program AppID.
 * @param appSecret - Mini Program app secret.
 * @param fetchImpl - injectable transport for tests.
 * @returns an exchanger resolving to the caller's openid.
 */
export function createWeChatCodeExchanger(
  appId: string,
  appSecret: string,
  fetchImpl: typeof fetch = globalThis.fetch,
): WeChatCodeExchanger {
  return async (code: string) => {
    const url = new URL(WECHAT_JSCODE2SESSION_URL)
    url.searchParams.set('appid', appId)
    url.searchParams.set('secret', appSecret)
    url.searchParams.set('js_code', code)
    url.searchParams.set('grant_type', 'authorization_code')
    let response: Response
    try {
      response = await fetchImpl(url, { method: 'GET' })
    } catch (error) {
      throw new WeChatLoginError(
        `mobile-gateway: WeChat endpoint unreachable: ${error instanceof Error ? error.message : String(error)}`,
      )
    }
    if (!response.ok) {
      throw new WeChatLoginError(`mobile-gateway: WeChat endpoint returned HTTP ${response.status}`)
    }
    let body: unknown
    try {
      body = await response.json()
    } catch {
      throw new WeChatLoginError('mobile-gateway: WeChat endpoint returned a non-JSON reply')
    }
    if (typeof body !== 'object' || body === null) {
      throw new WeChatLoginError('mobile-gateway: WeChat endpoint reply is not an object')
    }
    const record = body as Record<string, unknown>
    if (typeof record.errcode === 'number' && record.errcode !== 0) {
      throw new WeChatLoginError(`mobile-gateway: WeChat rejected the login code (errcode ${record.errcode})`)
    }
    if (typeof record.openid !== 'string' || record.openid === '') {
      throw new WeChatLoginError('mobile-gateway: WeChat reply carries no openid')
    }
    return { openid: record.openid }
  }
}
