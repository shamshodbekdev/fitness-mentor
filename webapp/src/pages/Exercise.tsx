import clsx from 'clsx'
import { AnimatePresence, m as motion } from 'framer-motion'
import { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import { ApiError } from '@/api/client'
import { qk, reportProgress, useCompleteExercise, useExercise, useMe } from '@/api/hooks'
import type { CompleteOut, ExerciseDetail } from '@/api/types'
import { Page } from '@/components/layout/Page'
import { Button } from '@/components/ui/Button'
import { Confetti } from '@/components/ui/Confetti'
import { Icon } from '@/components/ui/Icon'
import { Skeleton } from '@/components/ui/Skeleton'
import { ErrorState } from '@/components/ui/States'
import { useMainButton } from '@/hooks/telegram'
import { useT } from '@/i18n'
import { haptic } from '@/lib/telegram'

const fmt = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`

function Watermark({ text }: { text: string }) {
  const [pos, setPos] = useState({ x: 12, y: 12 })
  useEffect(() => {
    const id = setInterval(
      () => setPos({ x: 8 + Math.random() * 60, y: 8 + Math.random() * 70 }),
      4000,
    )
    return () => clearInterval(id)
  }, [])
  return (
    <motion.span
      aria-hidden="true"
      className="pointer-events-none absolute z-10 rounded bg-black/20 px-1.5 py-0.5 font-mono text-[11px] text-white/45 select-none"
      animate={{ left: `${pos.x}%`, top: `${pos.y}%` }}
      transition={{ duration: 2.5, ease: 'easeInOut' }}
    >
      ID {text}
    </motion.span>
  )
}

function Player({
  detail,
  viewerId,
  onProgress,
}: {
  detail: ExerciseDetail
  viewerId: number
  onProgress: (pct: number) => void
}) {
  const t = useT()
  const qc = useQueryClient()
  const wrap = useRef<HTMLDivElement>(null)
  const video = useRef<HTMLVideoElement>(null)
  const maxPct = useRef(detail.watched_pct)
  const reported = useRef(detail.watched_pct)
  const [playing, setPlaying] = useState(false)
  const [time, setTime] = useState(0)
  const [duration, setDuration] = useState(detail.video?.duration ?? 0)

  const report = useCallback(
    (force = false) => {
      const pct = Math.round(maxPct.current)
      if (
        force
          ? pct > reported.current
          : pct >= reported.current + 15 || (pct >= 90 && reported.current < 90)
      ) {
        reported.current = pct
        onProgress(pct)
      }
    },
    [onProgress],
  )

  useEffect(() => () => report(true), [report])

  if (!detail.video) {
    return (
      <div className="bg-surface-2 text-muted grid aspect-video place-items-center rounded-xl text-sm">
        {t('exercise.noVideo')}
      </div>
    )
  }

  const toggle = () => {
    const v = video.current
    if (!v) return
    haptic.tap()
    if (v.paused) void v.play()
    else v.pause()
  }

  const fullscreen = () => {
    const el = wrap.current as (HTMLDivElement & { webkitRequestFullscreen?: () => void }) | null
    const v = video.current as (HTMLVideoElement & { webkitEnterFullscreen?: () => void }) | null
    if (document.fullscreenElement) void document.exitFullscreen()
    else if (el?.requestFullscreen) void el.requestFullscreen()
    else if (el?.webkitRequestFullscreen) el.webkitRequestFullscreen()
    else v?.webkitEnterFullscreen?.()
  }

  return (
    <div
      ref={wrap}
      className="shadow-card relative aspect-video overflow-hidden rounded-xl bg-black [&:fullscreen]:rounded-none"
      onContextMenu={(e) => e.preventDefault()}
    >
      <video
        ref={video}
        src={detail.video.url}
        poster={detail.video.poster_url ?? undefined}
        playsInline
        preload="metadata"
        controlsList="nodownload noplaybackrate noremoteplayback"
        disablePictureInPicture
        className="size-full object-contain"
        onClick={toggle}
        onPlay={() => setPlaying(true)}
        onPause={() => {
          setPlaying(false)
          report(true)
        }}
        onLoadedMetadata={(e) =>
          setDuration(e.currentTarget.duration || detail.video?.duration || 0)
        }
        onTimeUpdate={(e) => {
          const v = e.currentTarget
          setTime(v.currentTime)
          if (v.duration > 0) {
            maxPct.current = Math.max(maxPct.current, (v.currentTime / v.duration) * 100)
            report()
          }
        }}
        onEnded={() => {
          maxPct.current = 100
          report(true)
        }}
        onError={() => void qc.invalidateQueries({ queryKey: qk.exercise(detail.id) })}
      />
      <Watermark text={String(viewerId)} />
      <AnimatePresence>
        {!playing && (
          <motion.button
            type="button"
            aria-label="Play"
            onClick={toggle}
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.9 }}
            className="bg-accent text-on-accent shadow-glow absolute inset-0 m-auto grid size-16 place-items-center rounded-full"
          >
            <Icon name="play" size={28} />
          </motion.button>
        )}
      </AnimatePresence>
      <div className="absolute inset-x-0 bottom-0 flex items-center gap-3 bg-gradient-to-t from-black/70 to-transparent px-3 pt-8 pb-2 text-white">
        <button
          type="button"
          aria-label={playing ? 'Pause' : 'Play'}
          onClick={toggle}
          className="grid size-9 place-items-center"
        >
          <Icon name={playing ? 'pause' : 'play'} size={18} />
        </button>
        <input
          type="range"
          aria-label="Seek"
          min={0}
          max={duration || 1}
          step={0.1}
          value={time}
          onChange={(e) => {
            if (video.current) video.current.currentTime = Number(e.target.value)
          }}
          className="h-1 flex-1 cursor-pointer accent-[#c6ff3d]"
        />
        <span className="tabular text-xs">
          {fmt(time)} / {fmt(duration)}
        </span>
        <button
          type="button"
          aria-label="Fullscreen"
          onClick={fullscreen}
          className="grid size-9 place-items-center"
        >
          <Icon name="expand" size={18} />
        </button>
      </div>
    </div>
  )
}

function Celebration({
  free,
  onClose,
  onUnlock,
}: {
  free: boolean
  onClose: () => void
  onUnlock: () => void
}) {
  const t = useT()
  return (
    <motion.div
      className="fixed inset-0 z-50 grid place-items-center bg-black/60 px-6 backdrop-blur-sm"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      role="dialog"
      aria-modal="true"
    >
      <Confetti />
      <motion.div
        initial={{ scale: 0.9, y: 20 }}
        animate={{ scale: 1, y: 0 }}
        className="bg-surface shadow-card relative w-full max-w-sm rounded-xl p-6 text-center"
      >
        <div className="bg-accent text-on-accent shadow-glow mx-auto mb-4 grid size-16 place-items-center rounded-full">
          <Icon name={free ? 'crown' : 'check'} size={30} strokeWidth={2.6} />
        </div>
        <h2 className="font-display text-title font-bold">
          {t(free ? 'exercise.freeDone' : 'exercise.dayDone')}
        </h2>
        <p className="text-muted mt-2 text-sm">
          {t(free ? 'exercise.freeDoneText' : 'exercise.dayDoneText')}
        </p>
        <Button block className="mt-6" onClick={free ? onUnlock : onClose}>
          {free ? t('home.unlockCta') : t('common.done')}
        </Button>
        {free && (
          <Button block variant="ghost" className="mt-1" onClick={onClose}>
            {t('common.back')}
          </Button>
        )}
      </motion.div>
    </motion.div>
  )
}

export default function ExercisePage() {
  const { id = '0' } = useParams()
  const exId = Number(id)
  const t = useT()
  const navigate = useNavigate()
  const qc = useQueryClient()
  const { data: me } = useMe()
  const q = useExercise(exId)
  const d = q.data
  const complete = useCompleteExercise(d?.goal ?? '', d?.week_number ?? 0, d?.day_number ?? 0)
  const [celebrate, setCelebrate] = useState<null | 'day' | 'free'>(null)
  const [justDone, setJustDone] = useState(false)
  const isDone = d?.state === 'done' || justDone

  useEffect(() => setJustDone(false), [exId])

  const afterComplete = useCallback(
    (res: CompleteOut) => {
      if (res.state !== 'done') return
      setJustDone(true)
      haptic.success()
      if (res.day_complete) setCelebrate('day')
      else if (d?.is_free && !me?.has_access) setCelebrate('free')
    },
    [d?.is_free, me?.has_access],
  )

  const markDone = () => {
    if (!d || isDone) return
    complete.mutate(d.id, { onSuccess: afterComplete })
  }

  const onProgress = useCallback(
    (pct: number) => {
      if (!d) return
      void reportProgress(d.id, pct)
        .then((res) => {
          if (res.state === 'done' && d.state !== 'done') {
            afterComplete(res)
            void qc.invalidateQueries({ queryKey: ['day', d.goal] })
            void qc.invalidateQueries({ queryKey: qk.exercise(d.id) })
          }
        })
        .catch(() => undefined)
    },
    [d, afterComplete, qc],
  )

  const native = useMainButton({
    text: isDone ? t('exercise.done') : t('exercise.markDone'),
    visible: !!d && !isDone,
    loading: complete.isPending,
    onClick: markDone,
  })

  if (q.isError) {
    const code = q.error instanceof ApiError ? q.error.code : ''
    return (
      <Page back>
        {code === 'paywall' || code === 'sequence' || code === 'week' ? (
          <div className="py-16 text-center">
            <div className="bg-surface-2 text-muted mx-auto mb-4 grid size-14 place-items-center rounded-full">
              <Icon name="lock" size={24} />
            </div>
            <p className="font-semibold">{t(`exercise.locked.${code}`)}</p>
            {code === 'paywall' && (
              <Button className="mt-6" onClick={() => navigate('/paywall')}>
                {t('home.unlockCta')}
              </Button>
            )}
          </div>
        ) : (
          <ErrorState onRetry={() => void q.refetch()} />
        )}
      </Page>
    )
  }

  return (
    <Page back bottomPad={!native}>
      {!d ? (
        <div className="space-y-4">
          <Skeleton className="aspect-video rounded-xl" />
          <Skeleton className="h-7 w-3/4" />
          <Skeleton className="h-20" />
        </div>
      ) : (
        <>
          <Player key={d.id} detail={d} viewerId={me?.tg_id ?? 0} onProgress={onProgress} />
          <p className="text-muted mt-5 text-xs font-semibold tracking-wide uppercase">
            {t('program.week', { n: d.week_number })} · {t('program.day', { n: d.day_number })} · #
            {d.order}
          </p>
          <h1 className="font-display text-title mt-1 font-bold">{d.title}</h1>

          <div className="mt-4 grid grid-cols-3 gap-2">
            {[
              { k: t('exercise.sets'), v: String(d.sets), icon: 'layers' as const },
              { k: t('exercise.reps'), v: d.reps, icon: 'repeat' as const },
              {
                k: t('exercise.rest'),
                v: d.rest_seconds ? `${d.rest_seconds}s` : '—',
                icon: 'clock' as const,
              },
            ].map((s) => (
              <div key={s.k} className="bg-surface-2 rounded-md px-3 py-3">
                <Icon name={s.icon} size={16} className="text-accent-ink" />
                <p className="tabular font-display mt-1.5 text-lg font-bold">{s.v}</p>
                <p className="text-muted text-xs">{s.k}</p>
              </div>
            ))}
          </div>

          {d.description && (
            <section className="border-line bg-surface mt-5 rounded-lg border p-4">
              <h2 className="mb-1.5 text-sm font-semibold">{t('exercise.technique')}</h2>
              <p className="text-muted text-sm leading-relaxed">{d.description}</p>
            </section>
          )}

          {!native && (
            <Button
              block
              className="mt-5"
              disabled={isDone}
              loading={complete.isPending}
              icon={<Icon name="check" size={18} strokeWidth={2.6} />}
              onClick={markDone}
            >
              {isDone ? t('exercise.done') : t('exercise.markDone')}
            </Button>
          )}

          <div className="mt-3 grid grid-cols-2 gap-2">
            <Button
              variant="secondary"
              disabled={!d.prev_id}
              icon={<Icon name="chevronLeft" size={18} />}
              onClick={() => d.prev_id && navigate(`/exercise/${d.prev_id}`, { replace: true })}
            >
              {t('exercise.prev')}
            </Button>
            <Button
              variant="secondary"
              disabled={!d.next_id || !isDone}
              className={clsx(isDone && d.next_id && 'ring-accent ring-1')}
              onClick={() => d.next_id && navigate(`/exercise/${d.next_id}`, { replace: true })}
            >
              {t('exercise.next')} <Icon name="chevronRight" size={18} />
            </Button>
          </div>
        </>
      )}
      <AnimatePresence>
        {celebrate && (
          <Celebration
            free={celebrate === 'free'}
            onUnlock={() => navigate('/paywall')}
            onClose={() => {
              setCelebrate(null)
              if (celebrate === 'day') navigate(-1)
            }}
          />
        )}
      </AnimatePresence>
    </Page>
  )
}
