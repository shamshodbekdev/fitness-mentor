import { AnimatePresence, m as motion } from 'framer-motion'
import { useToast } from '@/store/toast'

export function Toaster() {
  const message = useToast((s) => s.message)
  return (
    <div
      className="pointer-events-none fixed inset-x-0 top-4 z-50 flex justify-center"
      aria-live="polite"
    >
      <AnimatePresence>
        {message && (
          <motion.div
            initial={{ y: -20, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            exit={{ y: -20, opacity: 0 }}
            className="bg-ink text-bg shadow-card rounded-full px-4 py-2 text-sm font-semibold"
          >
            {message}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
