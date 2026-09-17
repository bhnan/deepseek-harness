/** The closed set of DSH RPC endpoints a mobile client may invoke, with per-call authorization rules. */

import type { RpcArgs } from './json.ts'

/** Rejection produced by an entry's argument policy. */
export interface AllowlistRejection {
  /** Stable error code surfaced to the mobile client. */
  readonly code: string
  /** Human-readable explanation safe to display. */
  readonly message: string
}

/** Authorization rules for one allowlisted endpoint. */
export interface AllowlistEntry {
  /**
   * Session ids that must exist in the owner's visible session list before
   * the call is forwarded. Absent or malformed ids reject with 400.
   */
  readonly requiredVisibleSessionIds: (args: RpcArgs) => readonly unknown[]
  /** Optional structural policy applied before ownership checks. */
  readonly validateArgs?: (args: RpcArgs) => AllowlistRejection | undefined
}

/** Read one string field, or undefined when absent or not a non-empty string. */
function stringField(args: RpcArgs, name: string): string | undefined {
  const value = args[name]
  return typeof value === 'string' && value !== '' ? value : undefined
}

/**
 * Policy for `session/create`: the phone may name a Workspace and an optional
 * preset, never a filesystem path; an explicit session id is adoption and is
 * additionally checked against the visible session list.
 * @param args - decoded request payload.
 * @returns a rejection, or undefined when the arguments are acceptable.
 */
function validateSessionCreateArgs(args: RpcArgs): AllowlistRejection | undefined {
  if (args.cwd !== undefined) {
    return {
      code: 'mobile/cwd-forbidden',
      message: 'session/create must address a Workspace, not a filesystem path',
    }
  }
  if (stringField(args, 'workspaceId') === undefined) {
    return {
      code: 'mobile/workspace-required',
      message: 'session/create requires a workspaceId',
    }
  }
  return undefined
}

/**
 * The mobile allowlist. Unary endpoints only: stream carriers (`session/follow`,
 * `session/control`, `workspace/follow`) arrive with the mux relay increment and
 * are intentionally absent here. Every non-listed endpoint is rejected before
 * any DSH traffic.
 */
export const RPC_ALLOWLIST: Readonly<Record<string, AllowlistEntry>> = Object.freeze({
  'session/list': {
    requiredVisibleSessionIds: () => [],
  },
  'session/create': {
    requiredVisibleSessionIds: args => (args.sessionId === undefined ? [] : [args.sessionId]),
    validateArgs: validateSessionCreateArgs,
  },
  'session/prompt': {
    requiredVisibleSessionIds: args => [args.sessionId],
  },
  'session/cancel': {
    requiredVisibleSessionIds: args => [args.sessionId],
  },
  'session/page': {
    requiredVisibleSessionIds: (args) => {
      const address = args.address
      if (typeof address !== 'object' || address === null) return [undefined]
      const record = address as RpcArgs
      if (record.kind === 'subagent') return [record.parentSessionId]
      return [record.sessionId]
    },
  },
})

/** Fixed URL prefix of the mobile RPC proxy route. */
export const MOBILE_RPC_ROUTE_PREFIX = '/mobile/v1/rpc/'

/**
 * Map an incoming request path to an allowlisted endpoint.
 * An endpoint is exactly `<namespace>/<method>`: one slash, both sides non-empty.
 * @param pathname - request URL pathname.
 * @returns the DSH endpoint name, or undefined when the path is not an RPC route.
 */
export function resolveRpcEndpoint(pathname: string): string | undefined {
  if (!pathname.startsWith(MOBILE_RPC_ROUTE_PREFIX)) return undefined
  const decoded = decodeURIComponent(pathname.slice(MOBILE_RPC_ROUTE_PREFIX.length))
  const parts = decoded.split('/')
  if (parts.length !== 2) return undefined
  const namespace = parts[0]
  const method = parts[1]
  if (namespace === undefined || namespace === '' || method === undefined || method === '') return undefined
  return decoded
}
