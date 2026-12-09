// /admin/tg: exchange Telegram WebApp initData for an admin session.
(() => {
  const root = document.getElementById('tg-login')
  if (!root) return
  const tg = window.Telegram && window.Telegram.WebApp
  const show = (name) =>
    document.querySelectorAll('[data-state]').forEach((el) => el.classList.toggle('hidden', el.dataset.state !== name))
  const user = tg && tg.initDataUnsafe && tg.initDataUnsafe.user
  const lang = user ? (user.language_code === 'uz' ? 'uz' : 'ru') : null
  if (lang) document.querySelectorAll(`[data-${lang}]`).forEach((el) => { el.textContent = el.dataset[lang] })
  document.querySelectorAll('[data-close]').forEach((b) => b.addEventListener('click', () => tg && tg.close()))
  if (!tg || !tg.initData) { show('outside'); return }
  tg.ready()
  tg.expand()
  if (root.dataset.loggedOut === '1') return
  const haptic = (kind) => tg.HapticFeedback && tg.HapticFeedback.notificationOccurred(kind)
  fetch('/admin/tg/auth' + (lang ? `?lang=${lang}` : ''), {
    method: 'POST',
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ init_data: tg.initData }),
  })
    .then(async (r) => {
      const body = await r.json().catch(() => ({}))
      if (r.ok && body.redirect) { haptic('success'); location.replace(body.redirect); return }
      haptic('error')
      show(body.error === 'denied' ? 'denied' : r.status === 429 ? 'limited' : 'expired')
    })
    .catch(() => { haptic('error'); show('expired') })
})()
