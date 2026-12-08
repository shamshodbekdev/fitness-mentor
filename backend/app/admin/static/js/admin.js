// Small progressive enhancements for the admin panel (no framework).
(() => {
  const csrf = () => document.body.getAttribute('hx-headers')?.match(/"X-CSRF-Token": "([^"]+)"/)?.[1] ?? ''

  window.fmToast = (text, ok = true) => {
    const box = document.getElementById('toast')
    if (!box) return
    const el = document.createElement('div')
    el.className = `mb-2 rounded-xl px-4 py-2 text-sm font-semibold shadow-lg ${ok ? 'bg-ink text-white' : 'bg-red-600 text-white'}`
    el.textContent = text
    box.appendChild(el)
    setTimeout(() => el.remove(), 2500)
  }

  document.addEventListener('htmx:afterRequest', (e) => {
    const msg = e.detail.xhr?.getResponseHeader('X-Toast')
    if (msg) window.fmToast(decodeURIComponent(msg), e.detail.successful)
  })

  // Drag-and-drop ordering: <tbody data-sortable="/admin/…/reorder">
  window.addEventListener('load', () => {
    document.querySelectorAll('[data-sortable]').forEach((el) => {
      if (!window.Sortable) return
      window.Sortable.create(el, {
        handle: '[data-handle]',
        animation: 150,
        onEnd: async () => {
          const ids = [...el.querySelectorAll('[data-id]')].map((r) => Number(r.dataset.id))
          const res = await fetch(el.dataset.sortable, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf() },
            body: JSON.stringify({ ids }),
          })
          window.fmToast(res.ok ? '✓' : '✗', res.ok)
          el.querySelectorAll('[data-order]').forEach((c, i) => (c.textContent = String(i + 1)))
        },
      })
    })
  })

  // Chunked video upload: <form data-upload="/admin/uploads" data-exercise="ID">
  window.fmUpload = async (input, exerciseId, labels) => {
    const file = input.files?.[0]
    if (!file) return
    const bar = document.getElementById(`upload-bar-${exerciseId}`)
    const status = document.getElementById(`upload-status-${exerciseId}`)
    const CHUNK = 5 * 1024 * 1024
    const headers = { 'X-CSRF-Token': csrf() }
    status.textContent = labels.uploading
    try {
      const init = await fetch('/admin/uploads', {
        method: 'POST',
        headers: { ...headers, 'Content-Type': 'application/json' },
        body: JSON.stringify({ filename: file.name, size: file.size, exercise_id: exerciseId }),
      })
      if (!init.ok) throw new Error(await init.text())
      const { upload_id } = await init.json()
      for (let offset = 0, i = 0; offset < file.size; offset += CHUNK, i++) {
        const res = await fetch(`/admin/uploads/${upload_id}/chunk?index=${i}&offset=${offset}`, {
          method: 'PUT',
          headers: { ...headers, 'Content-Type': 'application/octet-stream' },
          body: file.slice(offset, offset + CHUNK),
        })
        if (!res.ok) throw new Error(await res.text())
        bar.style.width = `${Math.min(100, ((offset + CHUNK) / file.size) * 100)}%`
      }
      status.textContent = labels.processing
      const done = await fetch(`/admin/uploads/${upload_id}/complete`, { method: 'POST', headers })
      if (!done.ok) throw new Error(await done.text())
      status.textContent = labels.done
      window.fmToast(labels.done)
      setTimeout(() => location.reload(), 800)
    } catch (err) {
      console.error(err)
      status.textContent = labels.failed
      window.fmToast(labels.failed, false)
    }
  }
})()
