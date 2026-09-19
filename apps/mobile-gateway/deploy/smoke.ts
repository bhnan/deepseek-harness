/** Read-only deployed gateway check; output excludes credentials and session content. */
import WebSocket from 'ws'
import assert from 'node:assert/strict'

async function main(): Promise<void> {
  const base = 'http://127.0.0.1:8790'
  const health = await fetch(base + '/mobile/v1/health')
  assert.equal(health.status, 200)
  const denied = await fetch(base + '/mobile/v1/rpc/session/list', { method: 'POST' })
  assert.equal(denied.status, 401)
  const login = await fetch(base + '/mobile/v1/auth/dev', { method: 'POST', headers: { authorization: `Bearer ${process.env.MOBILE_GATEWAY_DEV_SECRET}` } })
  assert.equal(login.status, 200)
  const { token } = await login.json() as { token: string }
  const headers = { authorization: `Bearer ${token}`, 'content-type': 'application/json' }
  const response = await fetch(base + '/mobile/v1/rpc/session/list', { method: 'POST', headers, body: JSON.stringify({ rpcId: 'gateway-deploy-smoke', args: {} }) })
  const result = await response.json() as { result: { ok: boolean; value: { items: { sessionId: string }[] } } }
  assert.equal(result.result.ok, true)
  const id = result.result.value.items[0]?.sessionId
  assert.ok(id)
  const ws = new WebSocket(base.replace('http:', 'ws:') + '/mobile/v1/remote.mux', { headers })
  try {
    await new Promise<void>((resolve, reject) => { ws.once('open', resolve); ws.once('error', reject) })
    const seen = new Set<string>()
    const received = new Promise<void>((resolve, reject) => {
      const timeout = setTimeout(() => reject(new Error('snapshot timeout')), 15_000)
      ws.on('message', (raw) => {
        const frame = JSON.parse(raw.toString()) as { type: string; streamId: string; error?: { code: string } }
        if (frame.type === 'error') { clearTimeout(timeout); reject(new Error(`stream ${frame.streamId}: ${frame.error?.code}`)); return }
        if (frame.type === 'item') seen.add(frame.streamId)
        if (seen.size === 3) { clearTimeout(timeout); resolve() }
      })
    })
    ws.send(JSON.stringify({ type: 'open', streamId: 'workspaces', endpoint: 'workspace/follow', payload: { args: {} } }))
    ws.send(JSON.stringify({ type: 'open', streamId: 'control', endpoint: 'session/control', payload: { args: {} } }))
    ws.send(JSON.stringify({ type: 'open', streamId: 'history', endpoint: 'session/follow', payload: { args: { request: { address: { kind: 'session', sessionId: id }, maxMessages: 1, assistantStream: true } } } }))
    await received
    for (const streamId of seen) ws.send(JSON.stringify({ type: 'cancel', streamId }))
    console.log(JSON.stringify({ health: 'pass', unauthenticatedRpc: 'rejected', realSessionList: 'pass', sessionCount: result.result.value.items.length, muxSnapshots: [...seen], modelPromptSent: false }))
  } finally {
    ws.terminate()
    await fetch(base + '/mobile/v1/auth/logout', { method: 'POST', headers })
  }
}
void main().catch((error) => { console.error(error instanceof Error ? error.message : 'smoke failed'); process.exitCode = 1 })
