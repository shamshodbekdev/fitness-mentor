import { m as motion } from 'framer-motion'

const COLORS = ['#c6ff3d', '#ffffff', '#34d399', '#fbbf24']

/** Deterministic pseudo-random in [0, 1) so the component stays pure. */
const rnd = (i: number, k: number) => {
  const v = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453
  return v - Math.floor(v)
}

const PARTS = Array.from({ length: 16 }, (_, i) => ({
  id: i,
  x: (rnd(i, 1) - 0.5) * 320,
  y: -120 - rnd(i, 2) * 160,
  r: rnd(i, 3) * 360,
  c: COLORS[i % COLORS.length],
}))

/** A light, dependency-free celebration burst (16 particles, GPU transforms only). */
export function Confetti() {
  return (
    <div
      className="pointer-events-none absolute inset-0 flex items-center justify-center"
      aria-hidden="true"
    >
      {PARTS.map((p) => (
        <motion.span
          key={p.id}
          className="absolute size-2.5 rounded-[2px]"
          style={{ background: p.c }}
          initial={{ x: 0, y: 0, opacity: 1, rotate: 0 }}
          animate={{ x: p.x, y: [0, p.y, p.y + 260], opacity: [1, 1, 0], rotate: p.r }}
          transition={{ duration: 1.6, ease: 'easeOut' }}
        />
      ))}
    </div>
  )
}
