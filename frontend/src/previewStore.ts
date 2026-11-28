function previewDatabase() {
  return new Promise<IDBDatabase>((resolve, reject) => {
    const request = indexedDB.open('pyrogate-previews', 1)
    request.onupgradeneeded = () => request.result.createObjectStore('preview')
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
}

export async function savePreview(id: string, file: File) {
  const db = await previewDatabase()
  try {
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction('preview', 'readwrite')
      tx.objectStore('preview').put({ id, file }, 'latest')
      tx.oncomplete = () => resolve()
      tx.onabort = () => reject(tx.error)
    })
  } finally { db.close() }
}

export async function loadPreview(id: string) {
  const db = await previewDatabase()
  try {
    return await new Promise<File | null>((resolve, reject) => {
      const request = db.transaction('preview').objectStore('preview').get('latest')
      request.onsuccess = () => resolve(request.result?.id === id ? request.result.file : null)
      request.onerror = () => reject(request.error)
    })
  } finally { db.close() }
}
