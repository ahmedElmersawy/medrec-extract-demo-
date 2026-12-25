// Calls to the AI services on the test server, through the app's own address (/svc). Each call carries the
// access code the person typed; a wrong code is forgotten, so the next AI action asks for it again.
/** Which consents are on, sent to the service with each call. */
export type ConsentFlags = { store: boolean; ai: boolean; abroad: boolean }

export type ApiError = { kind: 'code' | 'busy' | 'slow' | 'big' | 'net' | 'server'; status: number; message: string | null; code?: string | null }
export type ApiResult<T> = { ok: true; data: T; headers: Headers } | { ok: false; error: ApiError }

type Opts = { code: string; json?: unknown; form?: FormData; consent?: ConsentFlags; method?: string; onBadCode?: () => void }

/** The service's own error code (encrypted_document, url_not_allowed…), when it sent one. */
const codeOf = (d: unknown) => (d && typeof d === 'object' && 'error_code' in d ? String((d as { error_code: unknown }).error_code) : null)

export async function api<T>(path: string, o: Opts): Promise<ApiResult<T>> {
  const headers: Record<string, string> = { 'X-Internal-API-Key': o.code }
  if (o.json !== undefined) headers['Content-Type'] = 'application/json'
  if (o.consent) {
    const on = (['store', 'ai', 'abroad'] as const).filter((k) => o.consent![k])
    headers['X-Patient-Consent'] = on.join(',') || 'none'
  }
  let r: Response
  try {
    r = await fetch('/svc' + path, {
      method: o.method ?? (o.json !== undefined || o.form ? 'POST' : 'GET'),
      headers,
      body: o.form ?? (o.json !== undefined ? JSON.stringify(o.json) : undefined),
    })
  } catch {
    return { ok: false, error: { kind: 'net', status: 0, message: null } }
  }
  let data: unknown = null
  try { data = await r.json() } catch { /* the tunnel's own error page is not JSON */ }
  if (r.status === 401) o.onBadCode?.()
  if (!r.ok || data === null) {
    const kind: ApiError['kind'] = r.status === 401 ? 'code' : r.status === 413 ? 'big' : r.status === 504 ? 'slow' : r.status === 502 || r.status === 503 || r.status === 429 ? 'busy' : 'server'
    const message = data && typeof data === 'object' && 'message' in data ? String((data as { message: unknown }).message) : null
    return { ok: false, error: { kind, status: r.status, message, code: codeOf(data) } }
  }
  return { ok: true, data: data as T, headers: r.headers }
}

export const pdfUrl = (b64: string) => URL.createObjectURL(new Blob([Uint8Array.from(atob(b64), (c) => c.charCodeAt(0))], { type: 'application/pdf' }))

/** Upload with real sending progress (fetch cannot report it). Same errors and headers as api(). */
export function upload<T>(path: string, o: Opts & { form: FormData }, onProgress: (sentFraction: number) => void): Promise<ApiResult<T>> {
  return new Promise((resolve) => {
    const x = new XMLHttpRequest()
    x.open('POST', '/svc' + path)
    x.setRequestHeader('X-Internal-API-Key', o.code)
    if (o.consent) x.setRequestHeader('X-Patient-Consent', (['store', 'ai', 'abroad'] as const).filter((k) => o.consent![k]).join(',') || 'none')
    x.upload.onprogress = (e) => e.lengthComputable && onProgress(e.loaded / e.total)
    x.upload.onload = () => onProgress(1)
    x.onerror = () => resolve({ ok: false, error: { kind: 'net', status: 0, message: null } })
    x.onload = () => {
      let data: unknown = null
      try { data = JSON.parse(x.responseText) } catch { /* not JSON */ }
      if (x.status === 401) o.onBadCode?.()
      if (x.status < 200 || x.status >= 300 || data === null) {
        const kind: ApiError['kind'] = x.status === 401 ? 'code' : x.status === 413 ? 'big' : x.status === 504 ? 'slow' : [429, 502, 503].includes(x.status) ? 'busy' : 'server'
        const message = data && typeof data === 'object' && 'message' in data ? String((data as { message: unknown }).message) : null
        return resolve({ ok: false, error: { kind, status: x.status, message, code: codeOf(data) } })
      }
      const h = new Headers()
      x.getAllResponseHeaders().trim().split(/\r?\n/).forEach((line) => { const i = line.indexOf(':'); if (i > 0) h.append(line.slice(0, i).trim(), line.slice(i + 1).trim()) })
      resolve({ ok: true, data: data as T, headers: h })
    }
    x.send(o.form)
  })
}
