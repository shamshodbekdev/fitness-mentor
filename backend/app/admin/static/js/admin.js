// Small progressive enhancements for the admin panel (no framework).
(() => {
  const csrf = () => document.body.getAttribute('hx-headers')?.match(/"X-CSRF-Token": "([^"]+)"/)?.[1] ?? ''

  window.fmToast = (text, ok = true) => {
    const box = document.getElementById('toast')
    if (!box) return
    const el = document.createElement('div')
    el.className = `mb-2 rounded-xl px-4 py-2 text-sm font-semibold shadow-lg ${ok ? 'toast-ok' : 'bg-red-600 text-white'}`
    el.textContent = text
    box.appendChild(el)
    setTimeout(() => el.remove(), 2500)
  }

  // --- Telegram WebApp integration (no-op in a normal browser) ----------------------------
  const tg = window.Telegram?.WebApp
  const inTg = Boolean(tg?.initData) || document.documentElement.classList.contains('tg')
  const haptic = {
    notify: (kind) => inTg && tg?.HapticFeedback?.notificationOccurred(kind),
    tap: () => inTg && tg?.HapticFeedback?.impactOccurred('light'),
  }
  window.fmHaptic = haptic

  // --- Off-canvas menu --------------------------------------------------------------------
  const drawer = document.getElementById('sidebar')
  const backdrop = document.getElementById('backdrop')
  const drawerOpen = () => drawer?.classList.contains('open')
  const setDrawer = (open) => {
    if (!drawer) return
    drawer.classList.toggle('open', open)
    backdrop?.classList.toggle('hidden', !open)
    document.body.style.overflow = open ? 'hidden' : ''
    syncBackButton()
  }
  document.querySelectorAll('[data-drawer-open]').forEach((b) =>
    b.addEventListener('click', () => { haptic.tap(); setDrawer(true) }),
  )
  document.querySelectorAll('[data-drawer-close]').forEach((b) =>
    b.addEventListener('click', () => setDrawer(false)),
  )
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') setDrawer(false) })

  // --- BackButton: closes the menu, else goes back (or up one level) ------------------------
  const isRoot = location.pathname === '/admin/' || location.pathname === '/admin'
  const parentPath = () => {
    const parts = location.pathname.replace(/\/+$/, '').split('/')
    parts.pop()
    const up = parts.join('/') || '/admin'
    return up === '/admin' ? '/admin/' : up
  }
  const goBack = () => {
    if (drawerOpen()) return setDrawer(false)
    const ref = document.referrer
    if (ref && ref.startsWith(`${location.origin}/admin`) && history.length > 1) history.back()
    else location.href = parentPath()
  }
  function syncBackButton() {
    if (!inTg || !tg?.BackButton) return
    if (isRoot && !drawerOpen()) tg.BackButton.hide()
    else tg.BackButton.show()
  }
  if (inTg && tg) {
    document.documentElement.classList.add('tg')
    const applyScheme = () => document.documentElement.classList.toggle('dark', tg.colorScheme === 'dark')
    applyScheme()
    tg.onEvent?.('themeChanged', applyScheme)
    tg.ready?.()
    tg.expand?.()
    try {
      tg.setHeaderColor?.('secondary_bg_color')
      tg.setBackgroundColor?.('secondary_bg_color')
      tg.setBottomBarColor?.('bg_color')
    } catch { /* older clients */ }
    tg.BackButton?.onClick(goBack)
    syncBackButton()
    // Light tap feedback on navigation and buttons; outcome haptics come from htmx below.
    document.addEventListener('click', (e) => {
      if (e.target.closest('.btn, .nav-link, .bnav, [data-haptic]')) haptic.tap()
    })
    document.addEventListener('submit', (e) => {
      const kind = e.target.closest('[data-haptic]')?.dataset.haptic
      if (kind && !e.target.hasAttribute('hx-post')) haptic.notify(kind)
    })
  }

  document.addEventListener('htmx:afterRequest', (e) => {
    const msg = e.detail.xhr?.getResponseHeader('X-Toast')
    if (msg) window.fmToast(decodeURIComponent(msg), e.detail.successful)
    // Approve → success, reject/ban → warning, failure → error.
    const kind = e.detail.elt?.closest?.('[data-haptic]')?.dataset.haptic
    if (kind) haptic.notify(e.detail.successful ? kind : 'error')
  })

  // --- Declarative behaviours (CSP: no inline scripts or handlers anywhere) -----------------
  document.addEventListener('click', (e) => {
    const row = e.target.closest('tr[data-href]')
    if (row && !e.target.closest('a, button, input, select, textarea')) location.href = row.dataset.href
  })
  document.addEventListener('submit', (e) => {
    const msg = e.target.dataset?.confirm
    if (msg && !confirm(msg)) e.preventDefault()
  }, true)
  // Avatar photos: on a missing/broken image fall back to the initials underneath.
  document.addEventListener('error', (e) => {
    const img = e.target
    if (img instanceof HTMLImageElement && img.hasAttribute('data-avatar')) img.remove()
  }, true)
  document.querySelectorAll('img[data-avatar]').forEach((img) => {
    if (img.complete && img.naturalWidth === 0) img.remove() // failed before this script ran
  })
  document.querySelectorAll('[data-preview]').forEach((input) => {
    const out = document.getElementById(input.dataset.preview)
    const render = () => {
      // Telegram HTML subset preview: escape everything, then re-allow <b>, <i> and <a>.
      out.innerHTML = input.value
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
        .replace(/&lt;(\/?)(b|i)&gt;/g, '<$1$2>')
        .replace(/&lt;a href=&quot;(https?:\/\/[^&\s]+)&quot;&gt;/g, '<a href="$1" rel="noopener">')
        .replace(/&lt;\/a&gt;/g, '</a>')
        .replace(/\n/g, '<br>') || '…'
    }
    input.addEventListener('input', render)
  })
  document.querySelectorAll('input[type=file][data-upload]').forEach((input) => {
    input.addEventListener('change', () =>
      window.fmUpload(input, Number(input.dataset.upload), JSON.parse(input.dataset.labels)),
    )
  })
  document.querySelectorAll('video[data-preview-video]').forEach((el) => {
    fetch(`/admin/uploads/preview/${el.dataset.previewVideo}`)
      .then((r) => r.json())
      .then((v) => { el.src = v.url; if (v.poster_url) el.poster = v.poster_url })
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
