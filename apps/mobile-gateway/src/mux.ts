/** Authenticated, allowlisted relay for DSH multiplexed remote streams. */
import type { Server } from 'node:http'
import WebSocket, { WebSocketServer } from 'ws'
import type { GatewayDeps } from './gateway.ts'
import { isJsonObject } from './json.ts'

/** Attach the mobile mux endpoint and dispose upgraded sockets when HTTP stops.
 * @param server - gateway HTTP listener.
 * @param deps - owner token and upstream session services.
 */
export function attachMuxRelay(server: Server, deps: GatewayDeps): void {
  const wss = new WebSocketServer({ noServer: true, maxPayload: deps.config.maxRequestBodyBytes })
  server.on('upgrade', (req, socket, head) => {
    const token = req.headers.authorization?.match(/^Bearer (\S+)$/)?.[1]
    if (req.url !== '/mobile/v1/remote.mux' || !token || !deps.tokens.verify(token)) {
      socket.end('HTTP/1.1 401 Unauthorized\r\nConnection: close\r\n\r\n')
      return
    }
    wss.handleUpgrade(req, socket, head, (client) => {
      let upstream: WebSocket | undefined
      let stopped = false
      const active = new Set<string>()
      let pending = 0
      let awaitingPong = false
      let heartbeatTicks = 0
      client.on('pong', () => { awaitingPong = false })
      const valid = (): boolean => deps.tokens.verify(token)
      const isStopped = (): boolean => stopped
      const stop = (): void => {
        if (stopped) return
        stopped = true
        clearInterval(timer)
        upstream?.terminate()
        client.terminate()
        active.clear()
      }
      const timer = setInterval(() => {
        if (!valid()) stop()
        else if (++heartbeatTicks >= 15 && client.readyState === WebSocket.OPEN) {
          heartbeatTicks = 0
          if (awaitingPong) { stop(); return }
          awaitingPong = true
          client.ping()
        }
      }, 1000)
      timer.unref()
      const send = (body: unknown): void => {
        if (stopped) return
        if (!valid() || client.bufferedAmount > deps.config.maxRequestBodyBytes) { stop(); return }
        if (client.readyState === WebSocket.OPEN) client.send(JSON.stringify(body))
      }
      const reject = (streamId: string, code: string): void =>{  send({ type: 'error', streamId, error: { code, message: code, details: {} } }) }
      const openUpstream = async (force: boolean): Promise<WebSocket> => {
        const cookie = await deps.dsh.streamCookie(force)
        if (stopped) throw new Error('closed')
        const url = new URL('/api/remote.mux', deps.config.dshBaseUrl)
        url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
        const ws = new WebSocket(url, { headers: { cookie }, handshakeTimeout: 10_000, maxPayload: deps.config.maxRequestBodyBytes })
        upstream = ws
        let connected = false
        ws.on('error', () => { if (connected) stop() })
        ws.on('close', () => { if (connected) stop() })
        ws.on('message', (data, binary) => {
          try {
            if (binary) throw new Error('binary frame')
            const frame: unknown = JSON.parse((Array.isArray(data) ? Buffer.concat(data) : Buffer.isBuffer(data) ? data : Buffer.from(data)).toString('utf8'))
            if (!isJsonObject(frame) || typeof frame.streamId !== 'string' || !['item', 'end', 'error'].includes(String(frame.type))) throw new Error('invalid upstream frame')
            if (!active.has(frame.streamId)) return
            send(frame)
            if (frame.type !== 'item') active.delete(frame.streamId)
          } catch { stop() }
        })
        await new Promise<void>((resolve, rejectOpen) => {
          ws.once('open', () => { connected = true; resolve() })
          ws.once('unexpected-response', (_request, response) => {
            const failure = Object.assign(new Error('upstream handshake rejected'), { status: response.statusCode })
            response.resume()
            rejectOpen(failure)
            ws.terminate()
          })
          ws.once('error', rejectOpen)
          ws.once('close', () =>{  rejectOpen(new Error('upstream closed')) })
        })
        return ws
      }
      const ready = openUpstream(false).catch((error: unknown) => {
        if (!stopped && isJsonObject(error) && error.status === 401) return openUpstream(true)
        throw error
      })
      void ready.catch(stop)
      let queue = Promise.resolve()
      client.on('message', (data, binary) => {
        if (++pending > 64) { stop(); return }
        queue = queue.then(async () => {
          if (isStopped() || !valid()) { stop(); return }
          if (binary) throw new Error('binary frames not accepted')
          const frame: unknown = JSON.parse((Array.isArray(data) ? Buffer.concat(data) : Buffer.isBuffer(data) ? data : Buffer.from(data)).toString('utf8'))
          if (!isJsonObject(frame) || typeof frame.streamId !== 'string' || frame.streamId.length === 0 || frame.streamId.length > 128) throw new Error('invalid frame')
          const id = frame.streamId
          const ws = await ready
          if (isStopped() || !valid()) { stop(); return }
          if (frame.type === 'cancel') {
            if (active.delete(id)) ws.send(JSON.stringify({ type: 'cancel', streamId: id }))
            return
          }
          if (frame.type !== 'open' || active.has(id)) throw new Error('invalid open')
          if (active.size >= 32) { reject(id, 'mobile/stream-limit'); return }
          if (!['session/follow', 'session/control', 'workspace/follow'].includes(String(frame.endpoint))) {
            reject(id, 'mobile/method-not-allowlisted'); return
          }
          if (!isJsonObject(frame.payload) || Object.keys(frame.payload).length !== 1 || !isJsonObject(frame.payload.args)) throw new Error('invalid payload')
          const args = frame.payload.args
          if (frame.endpoint === 'session/follow') {
            if (Object.keys(args).length !== 1 || !isJsonObject(args.request) || !isJsonObject(args.request.address)) throw new Error('invalid follow request')
            const address = args.request.address
            // This increment exposes root sessions only; subagent addresses need their own authorization.
            if (address.kind !== 'session' || typeof address.sessionId !== 'string' || !(await deps.sessions.visibleSessionIds()).has(address.sessionId)) {
              reject(id, 'mobile/session-forbidden'); return
            }
          } else if (Object.keys(args).length !== 0) throw new Error('unexpected arguments')
          if (isStopped() || !valid()) { stop(); return }
          if (ws.bufferedAmount > deps.config.maxRequestBodyBytes) { stop(); return }
          active.add(id)
          ws.send(JSON.stringify({ type: 'open', streamId: id, endpoint: frame.endpoint, payload: frame.payload }))
        }).catch(stop).finally(() => { pending-- })
      })
      client.on('close', stop)
      client.on('error', stop)
    })
  })
  // HTTP server.close does not drain upgraded WebSockets itself.
  const close = server.close.bind(server)
  server.close = ((callback?: (error?: Error) => void) => {
    for (const client of wss.clients) client.terminate()
    wss.close()
    return close(callback)
  })
}
