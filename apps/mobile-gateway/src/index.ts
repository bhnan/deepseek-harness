/** Mobile gateway entry: resolve configuration, wire collaborators, listen, and shut down cleanly. */

import { resolveGatewayConfig } from './config.ts'
import { MobileTokenStore } from './tokens.ts'
import { createWeChatCodeExchanger } from './wechat.ts'
import { DshSessionClient } from './dsh-session.ts'
import { SessionDirectory } from './ownership.ts'
import { createGatewayServer } from './gateway.ts'

const config = resolveGatewayConfig(process.env)
const tokens = new MobileTokenStore(config.sessionTtlMs)
const dsh = new DshSessionClient({
  baseUrl: config.dshBaseUrl,
  username: config.dshUsername,
  password: config.dshPassword,
})
const sessions = new SessionDirectory(dsh)
const server = createGatewayServer({
  config,
  tokens,
  exchangeWeChatCode: createWeChatCodeExchanger(config.wechatAppId, config.wechatAppSecret),
  dsh,
  sessions,
})

server.listen(config.port, config.host, () => {
  console.log(`mobile-gateway: listening on port ${config.port}; DSH at ${config.dshBaseUrl}; owner binding active`)
})

for (const signal of ['SIGTERM', 'SIGINT'] as const) {
  process.on(signal, () => {
    server.close(() => process.exit(0))
    // In-flight requests get a grace period; force-exit if the drain stalls.
    setTimeout(() => process.exit(0), 5_000).unref()
  })
}
