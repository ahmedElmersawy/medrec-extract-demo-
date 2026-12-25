// Shared links ("Medical Share & Packet") in the test build: a tiny in-memory share_tokens table inside the Vite dev
// server. It keeps only ciphertext: the brief or packet is encrypted on the phone (AES-GCM) and the key travels in the
// link's # part, which browsers never send to a server. Each token has an expiry the person chose (24 hours, 7 days,
// one opening only, or until turned off, at most 90 days), can be revoked by the phone that made it, counts its views
// and logs each opening (time and kind of device; no IP address is kept). Nothing is written to disk; a restart
// forgets every link. A real release needs a proper service with the same rules.
import type { IncomingMessage, ServerResponse } from 'node:http'
import { randomBytes, timingSafeEqual } from 'node:crypto'
import type { Plugin } from 'vite'

type Expiry = '24h' | '7d' | 'once' | 'manual'
type ShareToken = {
  data: string; owner: string
  profile_id: string; packet_type: 'brief' | 'full_packet'; included_record_ids: string[]
  expiry: Expiry; expires_at: number; revoked_at: number | null; view_count: number
  opens: { at: string; device: string }[]
}
const share_tokens = new Map<string, ShareToken>()
const HOUR = 3_600_000, DAY = 24 * HOUR
const MAX_LINKS = 200, MAX_BYTES = 40_000_000, MAX_TOTAL = 400_000_000
const LIFE: Record<Expiry, number> = { '24h': DAY, '7d': 7 * DAY, once: 7 * DAY, manual: 90 * DAY }

const device = (ua = '') => /iPhone/.test(ua) ? 'iPhone' : /iPad/.test(ua) ? 'iPad' : /Android/.test(ua) ? 'Android phone' : /Macintosh/.test(ua) ? 'Mac' : /Windows/.test(ua) ? 'Windows computer' : 'A browser'
const same = (a: string, b: string) => a.length === b.length && timingSafeEqual(Buffer.from(a), Buffer.from(b))
const send = (res: ServerResponse, code: number, body: unknown) => { res.statusCode = code; res.setHeader('content-type', 'application/json'); res.setHeader('cache-control', 'no-store'); res.end(JSON.stringify(body)) }
const body = (req: IncomingMessage) => new Promise<string>((ok, bad) => {
  const chunks: Buffer[] = []; let n = 0
  req.on('data', (c: Buffer) => { n += c.length; if (n > MAX_BYTES) { bad(new Error('too big')); req.destroy() } else chunks.push(c) })
  req.on('end', () => ok(Buffer.concat(chunks).toString('utf8'))); req.on('error', bad)
})
const sweep = () => { const now = Date.now(); for (const [k, v] of share_tokens) if (v.expires_at + DAY < now) share_tokens.delete(k) }
const held = () => { let n = 0; for (const v of share_tokens.values()) n += v.data.length; return n }
const usedUp = (t: ShareToken) => t.expiry === 'once' && t.view_count > 0
const iso = (n: number) => new Date(n).toISOString()

export function shareServer(): Plugin {
  return {
    name: 'medora-share-links',
    // The same links in the dev server and in the built app's server (vite preview), which the public link uses.
    configureServer(server) { server.middlewares.use('/share', handle) },
    configurePreviewServer(server) { server.middlewares.use('/share', handle) },
  }
}

async function handle(req: IncomingMessage, res: ServerResponse) {
  try {
    sweep()
    const url = new URL(req.url ?? '/', 'http://x')
    const [, what, id] = url.pathname.split('/')
    if (req.method === 'POST' && what === 'new') {
      const j = JSON.parse(await body(req)) as { data?: string; expiry?: string; days?: number; packet_type?: string; included_record_ids?: unknown; profile_id?: string }
      if (typeof j.data !== 'string' || !j.data) return send(res, 400, { error: 'bad' })
      if (share_tokens.size >= MAX_LINKS || held() + j.data.length > MAX_TOTAL) return send(res, 503, { error: 'full' })
      const expiry: Expiry = (['24h', '7d', 'once', 'manual'] as const).find((e) => e === j.expiry) ?? (j.days === 1 ? '24h' : '7d')
      const lid = randomBytes(12).toString('base64url'), owner = randomBytes(18).toString('base64url')
      const t: ShareToken = {
        data: j.data, owner, profile_id: String(j.profile_id ?? '').slice(0, 40), packet_type: j.packet_type === 'full_packet' ? 'full_packet' : 'brief',
        included_record_ids: Array.isArray(j.included_record_ids) ? j.included_record_ids.map(String).slice(0, 500) : [],
        expiry, expires_at: Date.now() + LIFE[expiry], revoked_at: null, view_count: 0, opens: [],
      }
      share_tokens.set(lid, t)
      return send(res, 200, { id: lid, owner, expiresAt: iso(t.expires_at), expiry })
    }
    const t = id ? share_tokens.get(id) : undefined
    if (req.method === 'GET' && what === 'open') {
      if (!t) return send(res, 404, { error: 'gone' })
      if (t.revoked_at) return send(res, 410, { error: 'revoked' })
      if (usedUp(t)) return send(res, 410, { error: 'used' })
      if (t.expires_at < Date.now()) return send(res, 410, { error: 'expired' })
      t.view_count += 1
      t.opens = [...t.opens, { at: new Date().toISOString(), device: device(req.headers['user-agent']) }].slice(-50)
      const data = t.data
      if (t.expiry === 'once') t.data = '' // one opening only: the ciphertext is gone once it has been handed over
      return send(res, 200, { data, expiresAt: iso(t.expires_at), expiry: t.expiry, packet_type: t.packet_type })
    }
    const owner = String(req.headers['x-owner'] ?? '')
    if (!t || !owner || !same(owner, t.owner)) return send(res, 404, { error: 'gone' })
    if (req.method === 'GET' && what === 'status') return send(res, 200, { opens: t.opens, expiresAt: iso(t.expires_at), revoked: Boolean(t.revoked_at), revokedAt: t.revoked_at ? iso(t.revoked_at) : null, views: t.view_count, usedUp: usedUp(t), expiry: t.expiry })
    if (req.method === 'POST' && what === 'revoke') { t.revoked_at = Date.now(); t.data = ''; return send(res, 200, { revoked: true }) }
    return send(res, 404, { error: 'unknown' })
  } catch {
    return send(res, 400, { error: 'bad' })
  }
}
