// Full medical packet: the original files of each chosen document, and a ZIP of the packet.
// Files come from this phone only (IndexedDB page store, or the sample page). Nothing is uploaded here.
import type { Doc } from '../store'
import { getPages } from './pagestore'

export type PacketFile = { name: string; mime: string; blob: Blob }

const safe = (s: string) => s.replace(/[\\/:*?"<>|\u0000-\u001f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 60) || 'document'
const ext = (mime: string) => (mime === 'application/pdf' ? 'pdf' : mime === 'image/png' ? 'png' : mime === 'image/svg+xml' ? 'svg' : mime === 'image/webp' ? 'webp' : 'jpg')

/** The original files kept on this phone for one document; empty when only the read lines are kept. */
export async function docFiles(d: Doc): Promise<PacketFile[]> {
  const base = `${d.date} ${safe(d.title.en)}`
  if (d.sampleImage) {
    const r = await fetch(d.sampleImage).catch(() => null)
    if (!r?.ok) return []
    const blob = await r.blob()
    return [{ name: `${base}.${ext(blob.type)}`, mime: blob.type, blob }]
  }
  if (!d.pagesKey) return []
  const p = await getPages(d.pagesKey)
  if (p?.kind === 'pdf') return [{ name: `${base}.pdf`, mime: 'application/pdf', blob: p.blob }]
  if (p?.kind === 'images') return p.blobs.map((b, i) => ({ name: p.blobs.length > 1 ? `${base} p${i + 1}.${ext(b.type)}` : `${base}.${ext(b.type)}`, mime: b.type || 'image/jpeg', blob: b }))
  return []
}

export const toDataUrl = (b: Blob) => new Promise<string>((ok, bad) => { const r = new FileReader(); r.onload = () => ok(String(r.result)); r.onerror = bad; r.readAsDataURL(b) })
export const fromDataUrl = async (u: string) => (await fetch(u)).blob()
export const sizeText = (bytes: number, ar: boolean) => {
  const mb = bytes / 1_048_576
  return mb >= 1 ? `${mb.toFixed(1)} ${ar ? 'م.ب' : 'MB'}` : `${Math.max(1, Math.round(bytes / 1024))} ${ar ? 'ك.ب' : 'KB'}`
}

// ---------------------------------------------------------------- ZIP (stored, no compression: the files are already PDF or images)
const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0 } return t })()
const crc32 = (u: Uint8Array) => { let c = 0xffffffff; for (let i = 0; i < u.length; i++) c = CRC[(c ^ u[i]) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0 }

export async function makeZip(files: { name: string; blob: Blob }[]): Promise<Blob> {
  const enc = new TextEncoder()
  const parts: unknown[] = [], central: Uint8Array[] = []
  const seen = new Set<string>()
  let off = 0
  const d = new Date(), time = (d.getHours() << 11) | (d.getMinutes() << 5) | (d.getSeconds() >> 1), date = ((d.getFullYear() - 1980) << 9) | ((d.getMonth() + 1) << 5) | d.getDate()
  for (const f of files) {
    let name = f.name, i = 2
    while (seen.has(name)) name = f.name.replace(/(\.[a-z0-9]+)?$/i, (e) => ` (${i++})${e}`)
    seen.add(name)
    const n = enc.encode(name), data = new Uint8Array(await f.blob.arrayBuffer()), crc = crc32(data)
    const h = new DataView(new ArrayBuffer(30))
    h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x0800, true); h.setUint16(8, 0, true)
    h.setUint16(10, time, true); h.setUint16(12, date, true); h.setUint32(14, crc, true); h.setUint32(18, data.length, true); h.setUint32(22, data.length, true)
    h.setUint16(26, n.length, true); h.setUint16(28, 0, true)
    parts.push(h.buffer, n, data)
    const c = new DataView(new ArrayBuffer(46))
    c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint16(8, 0x0800, true); c.setUint16(10, 0, true)
    c.setUint16(12, time, true); c.setUint16(14, date, true); c.setUint32(16, crc, true); c.setUint32(20, data.length, true); c.setUint32(24, data.length, true)
    c.setUint16(28, n.length, true); c.setUint32(42, off, true)
    const cc = new Uint8Array(46 + n.length); cc.set(new Uint8Array(c.buffer)); cc.set(n, 46); central.push(cc)
    off += 30 + n.length + data.length
  }
  const size = central.reduce((a, c) => a + c.length, 0)
  const e = new DataView(new ArrayBuffer(22))
  e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true); e.setUint32(12, size, true); e.setUint32(16, off, true)
  return new Blob([...parts, ...central, e.buffer] as BlobPart[], { type: 'application/zip' })
}

/** The cover sheet as one HTML file that opens on any computer: the page's own styles are copied in. */
export function coverHtml(inner: string, title: string, lang: string) {
  let css = ''
  for (const s of Array.from(document.styleSheets)) { try { css += Array.from(s.cssRules).map((r) => r.cssText).join('\n') } catch { /* a sheet from another site */ } }
  return `<!DOCTYPE html><html lang="${lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${title.replace(/</g, '&lt;')}</title><style>${css}</style></head><body style="background:#fff"><main style="max-width:760px;margin:24px auto">${inner}</main></body></html>`
}

export function download(blob: Blob, name: string) {
  const u = URL.createObjectURL(blob), a = document.createElement('a')
  a.href = u; a.download = name; document.body.appendChild(a); a.click(); a.remove()
  setTimeout(() => URL.revokeObjectURL(u), 60_000)
}
