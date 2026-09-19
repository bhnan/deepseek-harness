/** Development entry: load ../.env, start the gateway, log the owner-capture hint. */

import { readFileSync, existsSync } from 'node:fs'
import { resolve } from 'node:path'
import { startGateway } from './server.ts'

/** Load KEY=VALUE pairs from a .env file into an environment view (existing env wins). */
function loadDotEnv(path: string): Record<string, string | undefined> {
  if (!existsSync(path)) return { ...process.env }
  const env: Record<string, string | undefined> = { ...process.env }
  for (const line of readFileSync(path, 'utf8').split('\n')) {
    const trimmed = line.trim()
    if (trimmed === '' || trimmed.startsWith('#')) continue
    const eq = trimmed.indexOf('=')
    if (eq <= 0) continue
    const key = trimmed.slice(0, eq).trim()
    const value = trimmed.slice(eq + 1).trim()
    if (!(key in env) || env[key] === undefined || env[key] === '') env[key] = value
  }
  return env
}

const env = loadDotEnv(resolve(process.cwd(), '../../.env'))

startGateway(env).catch((error: unknown) => {
  console.error('mobile-gateway: failed to start:', error instanceof Error ? error.message : error)
  process.exit(1)
})
