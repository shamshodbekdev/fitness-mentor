// Dashboard charts; data comes from <script type="application/json" id="daily-data">.
(() => {
  const el = document.getElementById('daily-data')
  if (!el || !window.Chart) return
  const daily = JSON.parse(el.textContent)
  const css = getComputedStyle(document.documentElement)
  const ink = css.getPropertyValue('--color-ink').trim() || '#0b0d10'
  Chart.defaults.color = css.getPropertyValue('--color-muted').trim() || '#5b6470'
  Chart.defaults.borderColor = 'rgba(127,127,127,.18)'
  const base = {
    responsive: true,
    maintainAspectRatio: true,
    plugins: { legend: { display: false } },
    scales: {
      y: { beginAtZero: true, ticks: { precision: 0 } },
      x: { grid: { display: false }, ticks: { maxRotation: 0, autoSkipPadding: 12 } },
    },
  }
  new Chart(document.getElementById('usersChart'), {
    type: 'line',
    data: {
      labels: daily.labels,
      datasets: [{ data: daily.users, borderColor: ink, backgroundColor: 'rgba(198,255,61,.35)', fill: true, tension: 0.35, pointRadius: 0 }],
    },
    options: base,
  })
  new Chart(document.getElementById('revenueChart'), {
    type: 'bar',
    data: { labels: daily.labels, datasets: [{ data: daily.revenue, backgroundColor: '#c6ff3d', borderRadius: 6 }] },
    options: base,
  })
})()
