/** Mobile session tokens: bearer credentials minted for the bound owner only. */

import { randomBytes } from 'node:crypto'

/** One issued mobile session. */
export interface MobileToken {
  /** Opaque bearer value presented in the Authorization header. */
  readonly token: string
  /** Absolute expiry in epoch milliseconds. */
  readonly expiresAt: number
}

/**
 * In-memory mobile token store. Tokens live only in this process: a restart
 * forces reauthentication, which keeps revocation semantics simple for a
 * single-owner deployment.
 */
export class MobileTokenStore {
  private readonly issued = new Map<string, number>()
  private readonly ttlMs: number
  private readonly now: () => number

  /**
   * @param ttlMs - token lifetime in milliseconds.
   * @param now - injectable clock for expiry tests.
   */
  constructor(ttlMs: number, now: () => number = Date.now) {
    this.ttlMs = ttlMs
    this.now = now
  }

  /**
   * Mint one fresh token for an already-verified owner.
   * @returns the token and its absolute expiry.
   */
  mint(notAfter: number = Infinity): MobileToken {
    const token = randomBytes(32).toString('hex')
    const expiresAt = Math.min(this.now() + this.ttlMs, notAfter)
    this.issued.set(token, expiresAt)
    return { token, expiresAt }
  }

  /**
   * Check one bearer value against live, unexpired tokens.
   * @param token - value from the Authorization header.
   * @returns true only while the token exists and has not expired.
   */
  verify(token: string): boolean {
    const expiresAt = this.issued.get(token)
    if (expiresAt === undefined) return false
    if (this.now() >= expiresAt) {
      this.issued.delete(token)
      return false
    }
    return true
  }

  /**
   * Revoke one token immediately (logout).
   * @param token - value from the Authorization header.
   * @returns true when a live token was removed.
   */
  revoke(token: string): boolean {
    return this.issued.delete(token)
  }
}
