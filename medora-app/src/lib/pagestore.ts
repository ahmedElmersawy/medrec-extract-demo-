// Page images of documents the person added, kept on this phone only (IndexedDB), so a source can open the real
// page later. A PDF is kept as the PDF (its text can be highlighted); photos are kept as the page images.
export type Stored = { kind: 'pdf'; blob: Blob } | { kind: 'images'; blobs: Blob[] } | { kind: 'audio'; blob: Blob }

const open = () => new Promise<IDBDatabase>((ok, bad) => {
  const r = indexedDB.open('medora-pages', 1)
  r.onupgradeneeded = () => r.result.createObjectStore('docs')
  r.onsuccess = () => ok(r.result); r.onerror = () => bad(r.error)
})
const tx = async <T>(mode: IDBTransactionMode, fn: (s: IDBObjectStore) => IDBRequest<T>) => {
  const db = await open()
  return new Promise<T>((ok, bad) => { const q = fn(db.transaction('docs', mode).objectStore('docs')); q.onsuccess = () => ok(q.result); q.onerror = () => bad(q.error) })
}
export const putPages = (id: string, v: Stored) => tx('readwrite', (s) => s.put(v, id)).catch(() => undefined)
export const getPages = (id: string) => tx<Stored | undefined>('readonly', (s) => s.get(id)).catch(() => undefined)
export const dropPages = (id: string) => tx('readwrite', (s) => s.delete(id)).catch(() => undefined)
