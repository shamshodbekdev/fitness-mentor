// Builds the web admin assets into backend/app/admin/static/dist:
//   - Tailwind CSS compiled from backend/app/admin/static/src/admin.css (scans the Jinja templates)
//   - self-hosted vendor scripts (htmx, Chart.js, SortableJS) copied from node_modules
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const admin = resolve(root, '../backend/app/admin/static')
const dist = resolve(admin, 'dist')
mkdirSync(dist, { recursive: true })

const vendor = {
  'htmx.min.js': 'htmx.org/dist/htmx.min.js',
  'chart.umd.min.js': 'chart.js/dist/chart.umd.min.js',
  'sortable.min.js': 'sortablejs/Sortable.min.js',
}
for (const [name, src] of Object.entries(vendor)) {
  copyFileSync(resolve(root, 'node_modules', src), resolve(dist, name))
}

// Tailwind resolves `@import 'tailwindcss'` relative to the input file, so compile a copy that
// lives inside webapp/ with the @source globs rewritten to absolute paths.
const srcDir = resolve(admin, 'src')
const css = readFileSync(resolve(srcDir, 'admin.css'), 'utf8').replace(
  /@source '([^']+)'/g,
  (_, rel) => `@source '${resolve(srcDir, rel)}'`,
)
const tmpDir = resolve(root, 'node_modules/.cache')
mkdirSync(tmpDir, { recursive: true })
const input = resolve(tmpDir, 'admin-input.css')
writeFileSync(input, css)
execFileSync(
  resolve(root, 'node_modules/.bin/tailwindcss'),
  ['-i', input, '-o', resolve(dist, 'admin.css'), '--minify'],
  { stdio: 'inherit', cwd: root },
)
console.log('admin assets built →', dist)
