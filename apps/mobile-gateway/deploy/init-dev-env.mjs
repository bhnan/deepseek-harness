/** Run as root with --env-file=/etc/dsh-web-auth.env; never prints credentials. */
import { randomBytes } from 'node:crypto'
import { writeFileSync } from 'node:fs'

const username = process.env.DSH_WEB_AUTH_USERNAME
const password = process.env.DSH_WEB_AUTH_PASSWORD
if (!username || !password) throw new Error('DSH password credentials unavailable')
const expiresAt = new Date(Date.now() + 23 * 60 * 60 * 1000).toISOString()
const entries = {
  NODE_ENV: 'development',
  MOBILE_GATEWAY_AUTH_MODE: 'development',
  MOBILE_GATEWAY_HOST: '127.0.0.1',
  MOBILE_GATEWAY_PORT: '8790',
  MOBILE_GATEWAY_DSH_BASE_URL: 'http://127.0.0.1:3080',
  MOBILE_GATEWAY_DSH_USERNAME: username,
  MOBILE_GATEWAY_DSH_PASSWORD: password,
  MOBILE_GATEWAY_OWNER_OPENID: 'development-owner',
  MOBILE_GATEWAY_DEV_SECRET: randomBytes(32).toString('hex'),
  MOBILE_GATEWAY_DEV_EXPIRES_AT: expiresAt,
  MOBILE_GATEWAY_SESSION_TTL_MINUTES: '60',
}
// systemd EnvironmentFile double-quoted values, not shell evaluation.
const quote = value => '"' + value.replaceAll('\\', '\\\\').replaceAll('"', '\\"') + '"'
for (const value of Object.values(entries)) if (/[\r\n\0]/.test(value)) throw new Error('unsupported environment value')
writeFileSync('/etc/dsh-mobile-gateway.env', Object.entries(entries).map(([key, value]) => `${key}=${quote(value)}`).join('\n') + '\n', { mode: 0o600, flag: 'wx' })
console.log(`Development credentials created; expire at ${expiresAt}; no credentials printed`)
