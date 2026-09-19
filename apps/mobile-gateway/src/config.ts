/** Environment-resolved gateway configuration; every field is validated at startup. */

/** Deployment facts the gateway cannot derive at runtime. */
export interface GatewayConfig {
  /** Listener address; development authentication is loopback-only. */
  readonly host: string
  /** Explicit authentication mode, defaulting to WeChat. */
  readonly authMode: 'wechat' | 'development'
  /** Bootstrap credential used only by the isolated development login. */
  readonly devSecret: string | undefined
  /** Absolute expiry for development login and its issued sessions. */
  readonly devExpiresAt: number | undefined
  /** TCP port the mobile BFF listens on. */
  readonly port: number
  /** Origin of the running DSH web service, for example `http://127.0.0.1:8787`. */
  readonly dshBaseUrl: string
  /** DSH password-login account name, resolved from server secret configuration. */
  readonly dshUsername: string
  /** DSH password-login secret, resolved from server secret configuration. */
  readonly dshPassword: string
  /** WeChat Mini Program AppID issued for this deployment. */
  readonly wechatAppId: string
  /** WeChat Mini Program app secret, retained only by this process. */
  readonly wechatAppSecret: string
  /** The single WeChat openid allowed to obtain a mobile session; empty in enrollment mode. */
  readonly ownerOpenId: string
  /** Whether the gateway is waiting for the first login to pin the owner openid. */
  readonly ownerEnrollment: boolean
  /** Mobile session token lifetime in milliseconds. */
  readonly sessionTtlMs: number
  /** Maximum accepted JSON body size in bytes. */
  readonly maxRequestBodyBytes: number
}

/** Raised when the environment cannot produce a usable configuration. */
export class ConfigError extends Error {}

/** Default listening port; deployments override it through the environment. */
const DEFAULT_PORT = 8790

/** Default mobile session lifetime: 12 hours. */
const DEFAULT_SESSION_TTL_MINUTES = 720

/** Default JSON body cap: Mini Program requests are small JSON documents. */
const DEFAULT_MAX_REQUEST_BODY_BYTES = 1024 * 1024

/**
 * Validate one required non-empty environment string.
 * @param env - process environment view.
 * @param name - environment variable name.
 * @returns the trimmed value.
 */
function requiredString(env: Record<string, string | undefined>, name: string): string {
  const value = env[name]?.trim()
  if (value === undefined || value === '') {
    throw new ConfigError(`mobile-gateway: environment variable ${name} is required`)
  }
  return value
}

/**
 * Validate one optional integer environment variable.
 * @param env - process environment view.
 * @param name - environment variable name.
 * @param fallback - value used when the variable is unset.
 * @param minimum - inclusive lower bound.
 * @returns the parsed value or the fallback.
 */
function optionalInteger(
  env: Record<string, string | undefined>,
  name: string,
  fallback: number,
  minimum: number,
): number {
  const raw = env[name]?.trim()
  if (raw === undefined || raw === '') return fallback
  const value = Number(raw)
  if (!Number.isInteger(value) || value < minimum) {
    throw new ConfigError(`mobile-gateway: ${name} must be an integer >= ${minimum}, got ${JSON.stringify(raw)}`)
  }
  return value
}

/**
 * Resolve and validate the gateway configuration from environment entries.
 * Fails loud at startup: a misconfigured gateway must not listen.
 * @param env - process environment view.
 * @returns the frozen configuration.
 */
export function resolveGatewayConfig(env: Record<string, string | undefined>): GatewayConfig {
  const authMode = env.MOBILE_GATEWAY_AUTH_MODE ?? 'wechat'
  if (authMode !== 'wechat' && authMode !== 'development') throw new ConfigError('invalid gateway auth mode')
  const host = env.MOBILE_GATEWAY_HOST ?? '127.0.0.1'
  let devSecret: string | undefined
  let devExpiresAt: number | undefined
  if (authMode === 'development') {
    if (env.NODE_ENV !== 'development' || host !== '127.0.0.1') throw new ConfigError('development authentication requires NODE_ENV=development and loopback binding')
    devSecret = requiredString(env, 'MOBILE_GATEWAY_DEV_SECRET')
    devExpiresAt = Date.parse(requiredString(env, 'MOBILE_GATEWAY_DEV_EXPIRES_AT'))
    if (devSecret.length < 32 || !Number.isFinite(devExpiresAt) || devExpiresAt <= Date.now() || devExpiresAt > Date.now() + 86_400_000) throw new ConfigError('development credentials must have >=32 characters and expire within 24 hours')
  } else if (env.MOBILE_GATEWAY_DEV_SECRET || env.MOBILE_GATEWAY_DEV_EXPIRES_AT) {
    throw new ConfigError('development credentials are forbidden in WeChat mode')
  }
  // Owner enrollment: an unset owner enters a log-and-reject bootstrap mode
  // instead of failing startup, so a test account can be pinned after its
  // first real login attempt.
  const ownerPresent = env.MOBILE_GATEWAY_OWNER_OPENID !== undefined && env.MOBILE_GATEWAY_OWNER_OPENID !== ''
  const dshBaseUrl = requiredString(env, 'MOBILE_GATEWAY_DSH_BASE_URL').replace(/\/+$/, '')
  let origin: URL
  try {
    origin = new URL(dshBaseUrl)
  } catch {
    throw new ConfigError(`mobile-gateway: MOBILE_GATEWAY_DSH_BASE_URL is not a URL: ${JSON.stringify(dshBaseUrl)}`)
  }
  if (origin.protocol !== 'http:' && origin.protocol !== 'https:') {
    throw new ConfigError(`mobile-gateway: MOBILE_GATEWAY_DSH_BASE_URL must be http(s), got ${origin.protocol}`)
  }
  if (origin.pathname !== '/') {
    throw new ConfigError('mobile-gateway: MOBILE_GATEWAY_DSH_BASE_URL must be an origin without a path suffix')
  }
  const port = optionalInteger(env, 'MOBILE_GATEWAY_PORT', DEFAULT_PORT, 1)
  if (port > 65_535) {
    throw new ConfigError(`mobile-gateway: MOBILE_GATEWAY_PORT must be <= 65535, got ${port}`)
  }
  const sessionTtlMinutes = optionalInteger(env, 'MOBILE_GATEWAY_SESSION_TTL_MINUTES', DEFAULT_SESSION_TTL_MINUTES, 1)
  const maxRequestBodyBytes = optionalInteger(env, 'MOBILE_GATEWAY_MAX_REQUEST_BODY_BYTES', DEFAULT_MAX_REQUEST_BODY_BYTES, 1)
  return Object.freeze({
    host, authMode, devSecret, devExpiresAt,
    port,
    dshBaseUrl,
    dshUsername: requiredString(env, 'MOBILE_GATEWAY_DSH_USERNAME'),
    dshPassword: requiredString(env, 'MOBILE_GATEWAY_DSH_PASSWORD'),
    wechatAppId: authMode === 'wechat' ? requiredString(env, 'MOBILE_GATEWAY_WECHAT_APPID') : '',
    wechatAppSecret: authMode === 'wechat' ? requiredString(env, 'MOBILE_GATEWAY_WECHAT_APPSECRET') : '',
    ownerOpenId: ownerPresent ? requiredString(env, 'MOBILE_GATEWAY_OWNER_OPENID') : '',
    ownerEnrollment: !ownerPresent,
    sessionTtlMs: sessionTtlMinutes * 60_000,
    maxRequestBodyBytes,
  })
}
