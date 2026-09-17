/** Minimal JSON narrowing shared by the gateway's wire parsing. */

/** Any object shape accepted from untrusted JSON bodies. */
export type RpcArgs = Record<string, unknown>

/**
 * Narrow one unknown value to a plain object.
 * @param value - decoded JSON value.
 * @returns true only for non-array, non-null objects.
 */
export function isJsonObject(value: unknown): value is RpcArgs {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}
