// Before anything is sent: what each chosen file is, whether Medora can read it, and, for photos, whether the
// picture is good enough (sharp, the whole page in view, no glare). All of it runs on this phone.

export type Issue = 'blur' | 'cut-top' | 'cut-bottom' | 'cut-left' | 'cut-right' | 'glare' | 'dark' | 'blank'
export type Kind = 'photo' | 'pdf' | 'data'
/** One chosen file. A PDF can hold several pages; a photo is one page. */
export type Page = {
  id: string
  file: File // what is sent: a photo is cropped to the page edges
  kind: Kind
  name: string
  previews: string[] // one image per page (object URLs), for the check step
  pages: number
  issue: Issue | null
  hash: string // of the original file, to notice a document added twice
}
export type Refusal =
  | { kind: 'unsupported'; ext: string }
  | { kind: 'locked' }
  | { kind: 'broken' }
  | { kind: 'empty' }
  | { kind: 'big'; mb: number }

const EXT_OK = ['pdf', 'jpg', 'jpeg', 'png', 'heic', 'heif', 'webp', 'docx', 'json', 'ndjson', 'zip', 'xml', 'txt']
const MAX_MB = 25

const newId = () => Math.random().toString(36).slice(2, 10)
export const extOf = (f: File) => (f.name.includes('.') ? f.name.split('.').pop()!.toLowerCase() : '')

async function hashOf(buf: ArrayBuffer): Promise<string> {
  if (globalThis.crypto?.subtle) {
    const d = await crypto.subtle.digest('SHA-256', buf)
    return Array.from(new Uint8Array(d), (b) => b.toString(16).padStart(2, '0')).join('')
  }
  // Not a secure page (no crypto.subtle): FNV-1a with the length is still enough to notice the same file twice.
  let h = 0x811c9dc5
  const a = new Uint8Array(buf)
  for (let i = 0; i < a.length; i++) { h ^= a[i]; h = Math.imul(h, 0x01000193) }
  return `fnv-${(h >>> 0).toString(16)}-${a.length}`
}

async function pdfjs() {
  const lib = await import('pdfjs-dist')
  lib.GlobalWorkerOptions.workerSrc = (await import('pdfjs-dist/build/pdf.worker.min.mjs?url')).default
  return lib
}

async function pdfPages(buf: ArrayBuffer): Promise<{ previews: string[]; pages: number } | Refusal> {
  const lib = await pdfjs()
  let doc
  try {
    doc = await lib.getDocument({ data: new Uint8Array(buf.slice(0)), password: '' }).promise
  } catch (e) {
    const name = (e as { name?: string })?.name
    return name === 'PasswordException' ? { kind: 'locked' } : { kind: 'broken' }
  }
  const previews: string[] = []
  for (let i = 1; i <= Math.min(doc.numPages, 12); i++) {
    const page = await doc.getPage(i)
    const vp = page.getViewport({ scale: 700 / page.getViewport({ scale: 1 }).width })
    const c = document.createElement('canvas')
    c.width = vp.width; c.height = vp.height
    await page.render({ canvas: c, viewport: vp }).promise
    previews.push(await blobUrl(c, 'image/jpeg', 0.82))
  }
  return { previews, pages: doc.numPages }
}

const blobUrl = (c: HTMLCanvasElement, type: string, q: number) =>
  new Promise<string>((res) => c.toBlob((b) => res(b ? URL.createObjectURL(b) : c.toDataURL(type, q)), type, q))
const toBlob = (c: HTMLCanvasElement) => new Promise<Blob | null>((res) => c.toBlob(res, 'image/jpeg', 0.9))

/** Reads a chosen file. A refusal comes with the reason in plain words on the screen that shows it. */
export async function readFile(f: File): Promise<Page | Refusal> {
  const ext = extOf(f)
  const isImage = f.type.startsWith('image/') || ['jpg', 'jpeg', 'png', 'heic', 'heif', 'webp'].includes(ext)
  const isPdf = f.type === 'application/pdf' || ext === 'pdf'
  if (!isImage && !isPdf && !EXT_OK.includes(ext)) return { kind: 'unsupported', ext: ext || f.type || '?' }
  if (f.size === 0) return { kind: 'empty' }
  if (f.size > MAX_MB * 1024 * 1024) return { kind: 'big', mb: Math.round(f.size / 1024 / 1024) }
  const buf = await f.arrayBuffer()
  const hash = await hashOf(buf)
  if (isPdf) {
    const r = await pdfPages(buf)
    if ('kind' in r) return r
    return { id: newId(), file: f, kind: 'pdf', name: f.name, previews: r.previews, pages: r.pages, issue: null, hash }
  }
  if (!isImage) return { id: newId(), file: f, kind: 'data', name: f.name, previews: [], pages: 1, issue: null, hash }
  const photo = await checkPhoto(f)
  return { id: newId(), file: photo?.file ?? f, kind: 'photo', name: f.name, previews: [photo?.preview ?? URL.createObjectURL(f)], pages: 1, issue: photo?.issue ?? null, hash }
}

function loadImage(f: File): Promise<HTMLImageElement | null> {
  return new Promise((res) => {
    const img = new Image()
    const url = URL.createObjectURL(f)
    img.onload = () => res(img)
    img.onerror = () => { URL.revokeObjectURL(url); res(null) } // HEIC outside Safari: sent as it is, unchecked
    img.src = url
  })
}

/** Finds the page in the photo and crops to it, then looks for blur, a cut-off edge, glare or darkness. */
export async function checkPhoto(f: File): Promise<{ file: File; preview: string; issue: Issue | null } | null> {
  const img = await loadImage(f)
  if (!img) return null
  const W = img.naturalWidth, H = img.naturalHeight
  const s = Math.min(1, 480 / Math.max(W, H))
  const w = Math.max(1, Math.round(W * s)), h = Math.max(1, Math.round(H * s))
  const c = document.createElement('canvas')
  c.width = w; c.height = h
  const ctx = c.getContext('2d', { willReadFrequently: true })!
  ctx.drawImage(img, 0, 0, w, h)
  const px = ctx.getImageData(0, 0, w, h).data
  const L = new Float32Array(w * h)
  for (let i = 0; i < w * h; i++) L[i] = 0.2126 * px[i * 4] + 0.7152 * px[i * 4 + 1] + 0.0722 * px[i * 4 + 2]

  const t = otsu(L)
  const bright = (i: number) => L[i] > t
  // Page bounds: rows and columns that are mostly paper.
  const rowFrac = (y: number, x0 = 0, x1 = w) => { let n = 0; for (let x = x0; x < x1; x++) n += +bright(y * w + x); return n / (x1 - x0) }
  const colFrac = (x: number, y0 = 0, y1 = h) => { let n = 0; for (let y = y0; y < y1; y++) n += +bright(y * w + x); return n / (y1 - y0) }
  let top = 0, bottom = h - 1, left = 0, right = w - 1
  while (top < h - 1 && rowFrac(top) < 0.5) top++
  while (bottom > top && rowFrac(bottom) < 0.5) bottom--
  while (left < w - 1 && colFrac(left, top, bottom + 1) < 0.5) left++
  while (right > left && colFrac(right, top, bottom + 1) < 0.5) right--
  const area = ((bottom - top + 1) * (right - left + 1)) / (w * h)
  const outside = meanOutside(L, w, h, top, bottom, left, right)
  const inside = meanRect(L, w, top, bottom, left, right)
  const found = area > 0.2 && area < 0.97 && outside !== null && inside - outside > 35
  const pb = { top, bottom, left, right }
  if (!found) { top = 0; bottom = h - 1; left = 0; right = w - 1 }

  // Cut off: the paper reaches the photo's edge and there is writing in the outermost strip.
  const edge = Math.max(2, Math.round(Math.min(w, h) * 0.025))
  const ink = inside * 0.55
  const inkIn = (x0: number, x1: number, y0: number, y1: number) => { let n = 0, all = 0; for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { all++; if (L[y * w + x] < ink) n++ } return all ? n / all : 0 }
  const touches = { top: top <= edge, bottom: bottom >= h - 1 - edge, left: left <= edge, right: right >= w - 1 - edge }
  // The table shows around the page but the paper runs off one edge: that side is cut, writing or not.
  const near = (v: number, lim: number) => Math.abs(v - lim) <= edge
  const runs = found ? [near(pb.top, 0), near(pb.bottom, h - 1), near(pb.left, 0), near(pb.right, w - 1)] : [false, false, false, false]
  const runOff: Issue | null = runs.filter(Boolean).length === 1 ? (['cut-top', 'cut-bottom', 'cut-left', 'cut-right'] as const)[runs.indexOf(true)] : null
  const cut: Issue | null = runOff ??
    (touches.bottom && inkIn(left, right + 1, h - edge, h) > 0.012 ? 'cut-bottom'
    : touches.top && inkIn(left, right + 1, 0, edge) > 0.012 ? 'cut-top'
    : touches.left && inkIn(0, edge, top, bottom + 1) > 0.012 ? 'cut-left'
    : touches.right && inkIn(w - edge, w, top, bottom + 1) > 0.012 ? 'cut-right' : null)

  // Glare: a patch of burnt-out white on paper that is otherwise not that bright.
  let burnt = 0, n = 0
  for (let y = top; y <= bottom; y++) for (let x = left; x <= right; x++) { n++; if (L[y * w + x] >= 250) burnt++ }
  const glare = inside < 225 && burnt / n > 0.05

  // Blur: how much the writing's edges change (variance of the Laplacian), on the page only.
  const sharp = lapVariance(L, w, top, bottom, left, right)
  const blur = sharp < 90

  // Blank: almost no writing anywhere on the page.
  const written = inkIn(left, right + 1, top, bottom + 1)
  const issue: Issue | null = inside < 85 ? 'dark' : written < 0.002 ? 'blank' : cut ?? (blur ? 'blur' : glare ? 'glare' : null)

  // The file that is sent: cropped to the page (full resolution, at most 2600 px on the long side).
  const k = 1 / s
  const sx = Math.max(0, Math.floor((found ? left - edge : 0) * k)), sy = Math.max(0, Math.floor((found ? top - edge : 0) * k))
  const sw = Math.min(W - sx, Math.ceil(((found ? right + edge : w - 1) - (found ? left - edge : 0) + 1) * k))
  const sh = Math.min(H - sy, Math.ceil(((found ? bottom + edge : h - 1) - (found ? top - edge : 0) + 1) * k))
  const z = Math.min(1, 2600 / Math.max(sw, sh))
  const out = document.createElement('canvas')
  out.width = Math.round(sw * z); out.height = Math.round(sh * z)
  out.getContext('2d')!.drawImage(img, sx, sy, sw, sh, 0, 0, out.width, out.height)
  const blob = found ? await toBlob(out) : null
  const file = blob ? new File([blob], f.name.replace(/\.\w+$/, '') + '.jpg', { type: 'image/jpeg' }) : f
  return { file, preview: await blobUrl(out, 'image/jpeg', 0.8), issue }
}

function otsu(L: Float32Array): number {
  const hist = new Array(256).fill(0)
  for (const v of L) hist[Math.min(255, Math.max(0, Math.round(v)))]++
  let sum = 0
  for (let i = 0; i < 256; i++) sum += i * hist[i]
  let wB = 0, sumB = 0, best = 0, t = 128
  for (let i = 0; i < 256; i++) {
    wB += hist[i]
    if (!wB) continue
    const wF = L.length - wB
    if (!wF) break
    sumB += i * hist[i]
    const mB = sumB / wB, mF = (sum - sumB) / wF
    const between = wB * wF * (mB - mF) ** 2
    if (between > best) { best = between; t = i }
  }
  return t
}

function meanRect(L: Float32Array, w: number, t: number, b: number, l: number, r: number) {
  let s = 0, n = 0
  for (let y = t; y <= b; y++) for (let x = l; x <= r; x++) { s += L[y * w + x]; n++ }
  return n ? s / n : 0
}

function meanOutside(L: Float32Array, w: number, h: number, t: number, b: number, l: number, r: number) {
  let s = 0, n = 0
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (y < t || y > b || x < l || x > r) { s += L[y * w + x]; n++ }
  return n > w * h * 0.03 ? s / n : null
}

function lapVariance(L: Float32Array, w: number, t: number, b: number, l: number, r: number) {
  let s = 0, s2 = 0, n = 0
  for (let y = Math.max(1, t); y < Math.min(b, Math.floor(L.length / w) - 1); y++) for (let x = Math.max(1, l); x < Math.min(r, w - 1); x++) {
    const i = y * w + x
    const v = L[i - w] + L[i + w] + L[i - 1] + L[i + 1] - 4 * L[i]
    s += v; s2 += v * v; n++
  }
  return n ? s2 / n - (s / n) ** 2 : 0
}

/** What a pasted link is, decided without opening it (nothing is sent anywhere to decide). */
export type LinkKind =
  | { kind: 'health'; link: string } // a SMART Health Link or Health Card: read by Medora's service
  | { kind: 'file'; url: string; host: string } // a file link from hospital storage the service may open
  | { kind: 'login'; host: string } // a patient portal: it needs the person to sign in there
  | { kind: 'other'; host: string } // any other site: not opened
  | { kind: 'insecure' } // http://
  | { kind: 'not-link' }

const PORTALS = /(^|\.)(mychart|myhealth|patientportal|portal|followmyhealth|myquest|patient\.labcorp|labcorp|questdiagnostics|athenapatient|kp|kaiserpermanente|healow|sehhaty|tawakkalna|nphies|mayoclinic|clevelandclinic|onemedical|myuhc)\b/i
const LOGIN_PATH = /\/(login|log-in|signin|sign-in|auth|oauth|sso|account|session)(\/|$|\?)/i
const FILE_HOSTS = [/\.amazonaws\.com$/i, /^storage\.googleapis\.com$/i] // the service's own allowlist (ALLOWED_URL_HOSTS)

export function classifyLink(raw: string): LinkKind {
  const s = raw.trim()
  if (/^shc:\//i.test(s) || /^shlink:\//i.test(s) || /#shlink:\//i.test(s)) return { kind: 'health', link: s }
  let u: URL
  try { u = new URL(s) } catch { return { kind: 'not-link' } }
  if (u.protocol === 'http:') return { kind: 'insecure' }
  if (u.protocol !== 'https:' || u.username || u.password || !u.hostname.includes('.')) return { kind: 'not-link' }
  const host = u.hostname.toLowerCase()
  if (/^\d+\.\d+\.\d+\.\d+$/.test(host) || host.startsWith('[') || host === 'localhost') return { kind: 'not-link' }
  if (PORTALS.test(host) || LOGIN_PATH.test(u.pathname)) return { kind: 'login', host }
  if (FILE_HOSTS.some((r) => r.test(host)) && !u.port) return { kind: 'file', url: u.href, host }
  return { kind: 'other', host }
}
