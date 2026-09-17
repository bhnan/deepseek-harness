/** Owner-visible session directory: the source of truth for every per-session authorization check. */

import type { DshSessionClient } from './dsh-session.ts'
import { DshSessionError } from './dsh-session.ts'
import { randomUUID } from 'node:crypto'

/**
 * Reads and briefly caches the set of session ids visible to the gateway's DSH
 * login. With single-owner binding, visibility equals authorization: a session
 * id outside this set is never forwarded.
 */
export class SessionDirectory {
  private readonly dsh: DshSessionClient
  private readonly cacheTtlMs: number
  private readonly now: () => number
  private cache: { readonly ids: ReadonlySet<string>; readonly cachedAt: number } | undefined

  /**
   * @param dsh - authenticated DSH RPC client.
   * @param options - cache lifetime and injectable clock.
   */
  constructor(dsh: DshSessionClient, options?: { cacheTtlMs?: number; now?: () => number }) {
    this.dsh = dsh
    this.cacheTtlMs = options?.cacheTtlMs ?? 2_000
    this.now = options?.now ?? Date.now
  }

  /**
   * List the currently visible session ids, serving a fresh cache when one exists.
   * @param signal - cancellation propagated to the DSH call.
   * @returns the visible session id set.
   */
  async visibleSessionIds(signal?: AbortSignal): Promise<ReadonlySet<string>> {
    const cached = this.cache
    if (cached !== undefined && this.now() - cached.cachedAt < this.cacheTtlMs) return cached.ids
    const envelope = await this.dsh.callRpc('session/list', randomUUID(), {}, signal)
    if (!envelope.result.ok) {
      throw new DshSessionError(
        `mobile-gateway: session/list failed during authorization: ${envelope.result.error.code}`,
      )
    }
    const value = envelope.result.value
    if (typeof value !== 'object' || value === null || !Array.isArray((value as { items?: unknown }).items)) {
      throw new DshSessionError('mobile-gateway: session/list returned an unexpected value form')
    }
    const ids = new Set<string>()
    for (const item of (value as { items: readonly unknown[] }).items) {
      const sessionId = typeof item === 'object' && item !== null ? (item as { sessionId?: unknown }).sessionId : undefined
      if (typeof sessionId === 'string' && sessionId !== '') ids.add(sessionId)
    }
    this.cache = { ids, cachedAt: this.now() }
    return ids
  }

  /** Drop the cached set; called after session/create so a new session is immediately visible. */
  invalidate(): void {
    this.cache = undefined
  }
}
