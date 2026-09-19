/** Gateway assembly: shared by the production entry and the dev entry. */

import { resolveGatewayConfig, type GatewayConfig } from './config.ts'
import { MobileTokenStore } from './tokens.ts'
import { createWeChatCodeExchanger, WeChatLoginError } from './wechat.ts'
import { DshSessionClient } from './dsh-session.ts'
import { SessionDirectory } from './ownership.ts'
import { createGatewayServer } from './gateway.ts'

/**
 * Resolve configuration and start listening. When `MOBILE_GATEWAY_OWNER_OPENID`
 * is unset, the gateway runs in enrollment mode: it logs the openid of every
 * login attempt so the operator can pin the owner, and rejects all logins until
 * then. This keeps "first login must not claim ownership" while making test
 * accounts bootstrappable.
 * @param env - environment view (preloaded .env + process.env).
 * @returns the started configuration, for callers that need it.
 */
export async function startGateway(env: Record<string, string | undefined>): Promise<GatewayConfig> {
  const config = resolveGatewayConfig(env)
  const tokens = new MobileTokenStore(config.sessionTtlMs)
  const dsh = new DshSessionClient({
    baseUrl: config.dshBaseUrl,
    username: config.dshUsername,
    password: config.dshPassword,
  })
  const sessions = new SessionDirectory(dsh)
  const exchanger = createWeChatCodeExchanger(config.wechatAppId, config.wechatAppSecret)
  const server = createGatewayServer({
    config,
    tokens,
    exchangeWeChatCode: config.ownerEnrollment
      ? async (code) => {
        let observed: { openid: string }
        try {
          observed = await exchanger(code)
        } catch (error) {
          console.error(
            'mobile-gateway: ENROLLMENT — code exchange failed:',
            error instanceof Error ? error.message : error,
          )
          throw error
        }
        console.log(`mobile-gateway: ENROLLMENT — observed login openid ${observed.openid}. To bind the owner, set MOBILE_GATEWAY_OWNER_OPENID=${observed.openid} and restart.`)
        throw new WeChatLoginError('mobile-gateway: owner enrollment pending; login rejected')
      }
      : exchanger,
    dsh,
    sessions,
  })

  await new Promise<void>((resolve, reject) => {
    server.once('error', reject)
    server.listen(config.port, config.host, () => resolve())
  })
  console.log(
    config.ownerEnrollment
      ? `mobile-gateway: listening on ${config.host}:${config.port} (ENROLLMENT mode: logins are rejected and logged; DSH at ${config.dshBaseUrl})`
      : `mobile-gateway: listening on ${config.host}:${config.port}; DSH at ${config.dshBaseUrl}; owner binding active`,
  )
  return config
}
