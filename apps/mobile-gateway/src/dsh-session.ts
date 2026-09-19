/** Server-side DSH browser-session lifecycle: login once, replay the cookie, re-login on expiry. */

/**
 * ServerResponse envelope relayed from the DSH `/api` carrier
 * (see `packages/client/connection/src/rpc.ts`).
 */
export interface DshRpcResultEnvelope {
  readonly type: 'server-response'
  readonly rpcId: string
  readonly result:
    | { readonly ok: true; readonly value: unknown }
    | { readonly ok: false; readonly error: { readonly code: string; readonly message: string; readonly details: unknown } }
}

/** Raised when the DSH login or RPC carrier fails at the transport level. */
export class DshSessionError extends Error {
  /** HTTP status from DSH when one was received; undefined for connection failures. */
  readonly status: number | undefined

  /**
   * @param message - failure description safe for operator logs.
   * @param status - HTTP status when DSH produced one.
   */
  constructor(message: string, status?: number) {
    super(message)
    this.status = status
  }
}

/** Lifespan assumed for a cookie that carries no expiry attributes; 401 retries cover drift. */
const FALLBACK_COOKIE_TTL_MS = 60 * 60_000

/** How a stored DSH login cookie is represented. */
interface StoredCookie {
  /** `name=value` pair replayed in the Cookie header. */
  readonly header: string
  /** Epoch milliseconds after which the cookie is refreshed proactively. */
  readonly expiresAt: number
}

/**
 * One authenticated browser session against the running DSH web service.
 * The DSH cookie never reaches the Mini Program: it lives and dies here.
 */
export class DshSessionClient {
  /** Get a server-only cookie for an authenticated mux handshake.
   * @param force - refresh after an upstream authentication failure.
   * @returns the Cookie request header, never a client response field.
   */
  async streamCookie(force = false): Promise<string> {
    await this.ensureLogin(force)
    if (!this.cookie) throw new DshSessionError('DSH login cookie unavailable')
    return this.cookie.header
  }
  private readonly baseUrl: string
  private readonly username: string
  private readonly password: string
  private readonly fetchImpl: typeof fetch
  private readonly now: () => number
  private cookie: StoredCookie | undefined
  private loginPromise: Promise<void> | undefined

  /**
   * @param options - DSH origin, password-login credentials, and injectable transports.
   */
  constructor(options: {
    baseUrl: string
    username: string
    password: string
    fetchImpl?: typeof fetch
    now?: () => number
  }) {
    this.baseUrl = options.baseUrl
    this.username = options.username
    this.password = options.password
    this.fetchImpl = options.fetchImpl ?? globalThis.fetch
    this.now = options.now ?? Date.now
  }

  /**
   * Invoke one allowlisted DSH RPC endpoint with the client-minted request id.
   * A 401 triggers exactly one re-login and one retry; a second 401 fails loud.
   * @param endpoint - RPC endpoint below `/api`, for example `session/prompt`.
   * @param rpcId - caller-minted correlation id preserved on the response.
   * @param args - RPC request payload forwarded as the envelope payload.
   * @param signal - cancellation propagated to the transport.
   * @returns the DSH response envelope, relayed verbatim.
   */
  async callRpc(endpoint: string, rpcId: string, args: unknown, signal?: AbortSignal): Promise<DshRpcResultEnvelope> {
    await this.ensureLogin()
    let response = await this.postRpc(endpoint, rpcId, args, signal)
    if (response.status === 401) {
      await this.ensureLogin(true)
      response = await this.postRpc(endpoint, rpcId, args, signal)
      if (response.status === 401) {
        throw new DshSessionError('mobile-gateway: DSH rejected the request after re-login (HTTP 401)', 401)
      }
    }
    if (!response.ok) {
      throw new DshSessionError(`mobile-gateway: DSH returned HTTP ${response.status} for ${endpoint}`, response.status)
    }
    let body: unknown
    try {
      body = await response.json()
    } catch {
      throw new DshSessionError(`mobile-gateway: DSH returned a non-JSON reply for ${endpoint}`)
    }
    if (!isServerResponse(body)) {
      throw new DshSessionError(`mobile-gateway: DSH reply for ${endpoint} is not a server-response envelope`)
    }
    return body
  }

  /**
   * Exchange the configured credentials for a browser session cookie.
   * @param force - re-login even when a possibly-live cookie is held.
   */
  private async ensureLogin(force: boolean = false): Promise<void> {
    if (!force && this.cookie !== undefined && this.now() < this.cookie.expiresAt) return
    // Concurrent callers share one in-flight login so a burst after expiry
    // does not stampede the DSH form endpoint.
    this.loginPromise ??= this.login().finally(() => {
      this.loginPromise = undefined
    })
    await this.loginPromise
  }

  /**
   * POST the password-login form and retain the issued cookie.
   * Failure messages never include the password.
   */
  private async login(): Promise<void> {
    const form = new URLSearchParams({ username: this.username, password: this.password })
    let response: Response
    try {
      response = await this.fetchImpl(`${this.baseUrl}/auth/login`, {
        method: 'POST',
        headers: { 'content-type': 'application/x-www-form-urlencoded' },
        body: form.toString(),
        redirect: 'manual',
      })
    } catch (error) {
      throw new DshSessionError(
        `mobile-gateway: DSH login endpoint unreachable: ${error instanceof Error ? error.message : String(error)}`,
      )
    }
    if (response.status !== 303) {
      throw new DshSessionError(`mobile-gateway: DSH login failed (HTTP ${response.status})`, response.status)
    }
    const rawCookies = response.headers.getSetCookie()
    const issued = rawCookies
      .map(candidate => candidate.split(';', 1)[0] ?? '')
      .find(header => header.includes('=') && header.length > 0)
    if (issued === undefined) {
      throw new DshSessionError('mobile-gateway: DSH login succeeded but issued no cookie')
    }
    this.cookie = { header: issued, expiresAt: this.cookieExpiry(rawCookies) }
  }

  /**
   * Derive the stored cookie's expiry from Max-Age or Expires attributes.
   * @param setCookies - raw Set-Cookie headers from the login reply.
   * @returns epoch milliseconds after which the cookie should be refreshed.
   */
  private cookieExpiry(setCookies: readonly string[]): number {
    const now = this.now()
    for (const raw of setCookies) {
      const maxAge = /(?:^|;\s*)max-age=(\d+)/i.exec(raw)
      if (maxAge !== null) return now + Number(maxAge[1]) * 1000
      const expires = /(?:^|;\s*)expires=([^;]+)/i.exec(raw)
      if (expires !== null) {
        const at = Date.parse(expires[1] ?? '')
        if (!Number.isNaN(at)) return at
      }
    }
    return now + FALLBACK_COOKIE_TTL_MS
  }

  /**
   * POST one RPC envelope with the retained cookie.
   * @param endpoint - RPC endpoint below `/api`.
   * @param rpcId - caller-minted correlation id.
   * @param args - RPC request payload.
   * @param signal - cancellation propagated to the transport.
   * @returns the raw DSH HTTP response.
   */
  private postRpc(endpoint: string, rpcId: string, args: unknown, signal?: AbortSignal): Promise<Response> {
    const cookie = this.cookie
    if (cookie === undefined) throw new DshSessionError('mobile-gateway: internal error — RPC without a login cookie')
    const parameter = endpoint === 'session/list' ? '_request' : 'request'
    const envelope = { type: 'client-request', rpcId, method: endpoint, payload: { args: { [parameter]: args } } }
    return this.fetchImpl(`${this.baseUrl}/api/${endpoint}`, {
      method: 'POST',
      headers: { 'content-type': 'application/json', cookie: cookie.header },
      body: JSON.stringify(envelope),
      ...(signal === undefined ? {} : { signal }),
    })
  }
}

/**
 * Narrow one decoded DSH reply to the response envelope.
 * @param value - parsed JSON body.
 * @returns true for a well-formed server-response envelope.
 */
function isServerResponse(value: unknown): value is DshRpcResultEnvelope {
  if (typeof value !== 'object' || value === null) return false
  const record = value as Record<string, unknown>
  return record.type === 'server-response' && typeof record.rpcId === 'string' && typeof record.result === 'object' && record.result !== null
}
