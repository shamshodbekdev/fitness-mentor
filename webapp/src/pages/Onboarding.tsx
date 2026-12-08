import clsx from 'clsx'
import { AnimatePresence, m as motion } from 'framer-motion'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMe, useSaveProfile } from '@/api/hooks'
import type { Profile, ProfileIn } from '@/api/types'
import { Page } from '@/components/layout/Page'
import { Button } from '@/components/ui/Button'
import { Icon, type IconName } from '@/components/ui/Icon'
import { useT, type TKey } from '@/i18n'
import { cloudSet, haptic } from '@/lib/telegram'

type Step =
  'welcome' | 'goal' | 'sex' | 'age' | 'height' | 'weight' | 'activity' | 'experience' | 'result'
const STEPS: Step[] = [
  'welcome',
  'goal',
  'sex',
  'age',
  'height',
  'weight',
  'activity',
  'experience',
  'result',
]

function Choice({
  selected,
  onClick,
  icon,
  title,
  text,
}: {
  selected: boolean
  onClick: () => void
  icon?: IconName
  title: string
  text?: string
}) {
  return (
    <button
      type="button"
      role="radio"
      aria-checked={selected}
      onClick={() => {
        haptic.select()
        onClick()
      }}
      className={clsx(
        'flex min-h-16 w-full items-center gap-4 rounded-lg border p-4 text-left transition',
        selected ? 'border-accent bg-accent/10' : 'border-line bg-surface',
      )}
    >
      {icon && (
        <span
          className={clsx(
            'grid size-11 shrink-0 place-items-center rounded-md',
            selected ? 'bg-accent text-on-accent' : 'bg-surface-2',
          )}
        >
          <Icon name={icon} size={22} />
        </span>
      )}
      <span className="flex-1">
        <span className="block font-semibold">{title}</span>
        {text && <span className="text-muted block text-sm">{text}</span>}
      </span>
      {selected && <Icon name="check" className="text-accent-ink" />}
    </button>
  )
}

function NumberPicker({
  value,
  onChange,
  min,
  max,
  step = 1,
  unit,
}: {
  value: number
  onChange: (v: number) => void
  min: number
  max: number
  step?: number
  unit: string
}) {
  const clamp = (v: number) => Math.min(max, Math.max(min, Math.round(v / step) * step))
  return (
    <div className="flex flex-col items-center py-6">
      <div className="flex items-center gap-6">
        <button
          type="button"
          aria-label="-"
          onClick={() => {
            haptic.select()
            onChange(clamp(value - step))
          }}
          className="bg-surface-2 grid size-14 place-items-center rounded-full text-2xl font-bold"
        >
          −
        </button>
        <p className="tabular font-display w-36 text-center text-6xl font-bold">
          {step < 1 ? value.toFixed(1) : value}
        </p>
        <button
          type="button"
          aria-label="+"
          onClick={() => {
            haptic.select()
            onChange(clamp(value + step))
          }}
          className="bg-surface-2 grid size-14 place-items-center rounded-full text-2xl font-bold"
        >
          +
        </button>
      </div>
      <p className="text-muted mt-2">{unit}</p>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        aria-label={unit}
        onChange={(e) => onChange(clamp(Number(e.target.value)))}
        className="mt-6 w-full accent-[#c6ff3d]"
      />
    </div>
  )
}

export default function Onboarding() {
  const t = useT()
  const navigate = useNavigate()
  const { data: me } = useMe()
  const save = useSaveProfile()
  const [i, setI] = useState(0)
  const [form, setForm] = useState<ProfileIn>({
    goal: (me?.profile?.goal_slug as ProfileIn['goal']) ?? 'mass',
    sex: me?.profile?.sex ?? 'male',
    age: me?.profile?.age ?? 25,
    height_cm: me?.profile?.height_cm ?? 175,
    weight_kg: me?.profile?.weight_kg ?? 70,
    activity: (me?.profile?.activity as ProfileIn['activity']) ?? 'moderate',
    experience: (me?.profile?.experience as ProfileIn['experience']) ?? 'beginner',
  })
  const [result, setResult] = useState<Profile | null>(null)
  const step = STEPS[i] ?? 'welcome'
  const set = <K extends keyof ProfileIn>(k: K, v: ProfileIn[K]) =>
    setForm((f) => ({ ...f, [k]: v }))

  const next = () => {
    if (step === 'experience') {
      save.mutate(form, {
        onSuccess: (p) => {
          haptic.success()
          setResult(p)
          setI((x) => x + 1)
        },
      })
      return
    }
    if (step === 'result') {
      navigate(`/goal/${form.goal}`, { replace: true })
      return
    }
    setI((x) => x + 1)
  }

  const skip = () => {
    void cloudSet('onboarding_skipped', '1')
    navigate('/', { replace: true })
  }

  const titles: Partial<Record<Step, TKey>> = {
    goal: 'onb.goal',
    sex: 'onb.sex',
    age: 'onb.age',
    height: 'onb.height',
    weight: 'onb.weight',
    activity: 'onb.activity',
    experience: 'onb.experience',
    result: 'onb.result',
  }

  return (
    <Page className="flex min-h-dvh flex-col" bottomPad={false}>
      <div className="flex items-center gap-3 pt-4">
        {i > 0 && step !== 'result' && (
          <button
            type="button"
            aria-label={t('common.back')}
            onClick={() => setI((x) => x - 1)}
            className="bg-surface-2 grid size-11 place-items-center rounded-full"
          >
            <Icon name="chevronLeft" />
          </button>
        )}
        <div className="flex flex-1 gap-1">
          {STEPS.slice(1).map((s, idx) => (
            <span
              key={s}
              className={clsx('h-1 flex-1 rounded-full', idx < i ? 'bg-accent' : 'bg-surface-2')}
            />
          ))}
        </div>
        {step !== 'result' && (
          <button
            type="button"
            onClick={skip}
            className="text-muted min-h-11 px-2 text-sm font-semibold"
          >
            {t('common.skip')}
          </button>
        )}
      </div>

      <AnimatePresence mode="wait">
        <motion.div
          key={step}
          initial={{ opacity: 0, x: 24 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -24 }}
          transition={{ duration: 0.22 }}
          className="flex-1 pt-8"
        >
          {step === 'welcome' ? (
            <div className="pt-10 text-center">
              <div className="bg-accent text-on-accent shadow-glow mx-auto grid size-20 place-items-center rounded-full">
                <Icon name="sparkles" size={36} />
              </div>
              <h1 className="font-display text-display mt-6 font-bold">{t('onb.welcome')}</h1>
              <p className="text-muted mx-auto mt-3 max-w-[30ch]">{t('onb.welcomeText')}</p>
            </div>
          ) : (
            <h1 className="font-display text-title mb-6 font-bold">
              {t(titles[step] ?? 'onb.goal')}
            </h1>
          )}

          <div role="radiogroup" className="space-y-3">
            {step === 'goal' && (
              <>
                <Choice
                  selected={form.goal === 'mass'}
                  onClick={() => set('goal', 'mass')}
                  icon="dumbbell"
                  title={t('goal.mass')}
                />
                <Choice
                  selected={form.goal === 'loss'}
                  onClick={() => set('goal', 'loss')}
                  icon="flame"
                  title={t('goal.loss')}
                />
              </>
            )}
            {step === 'sex' && (
              <>
                <Choice
                  selected={form.sex === 'male'}
                  onClick={() => set('sex', 'male')}
                  title={t('onb.male')}
                />
                <Choice
                  selected={form.sex === 'female'}
                  onClick={() => set('sex', 'female')}
                  title={t('onb.female')}
                />
              </>
            )}
            {step === 'activity' &&
              (['sedentary', 'light', 'moderate', 'active', 'very_active'] as const).map((a) => (
                <Choice
                  key={a}
                  selected={form.activity === a}
                  onClick={() => set('activity', a)}
                  title={t(`onb.act.${a}`)}
                  text={t(`onb.act.${a}.d`)}
                />
              ))}
            {step === 'experience' &&
              (['beginner', 'intermediate', 'advanced'] as const).map((x) => (
                <Choice
                  key={x}
                  selected={form.experience === x}
                  onClick={() => set('experience', x)}
                  title={t(`onb.exp.${x}`)}
                />
              ))}
          </div>
          {step === 'age' && (
            <NumberPicker
              value={form.age}
              onChange={(v) => set('age', v)}
              min={12}
              max={90}
              unit=""
            />
          )}
          {step === 'height' && (
            <NumberPicker
              value={form.height_cm}
              onChange={(v) => set('height_cm', v)}
              min={120}
              max={230}
              unit={t('common.cm')}
            />
          )}
          {step === 'weight' && (
            <NumberPicker
              value={form.weight_kg}
              onChange={(v) => set('weight_kg', v)}
              min={30}
              max={250}
              step={0.5}
              unit={t('common.kg')}
            />
          )}

          {step === 'result' && result && (
            <div>
              <p className="text-muted -mt-3 mb-5 text-sm">{t('onb.resultText')}</p>
              <div className="rounded-xl bg-[#0b0d10] p-6 text-center text-white ring-1 ring-white/10">
                <p className="text-sm text-white/60">{t('onb.target')}</p>
                <p className="tabular font-display text-accent mt-1 text-5xl font-bold">
                  {result.target_kcal}
                </p>
                <p className="text-sm text-white/60">{t('common.kcal')}</p>
                <div className="mt-5 grid grid-cols-3 gap-2 text-left">
                  {[
                    [t('nutrition.protein'), result.protein_g],
                    [t('nutrition.fat'), result.fat_g],
                    [t('nutrition.carbs'), result.carbs_g],
                  ].map(([k, v]) => (
                    <div key={String(k)} className="rounded-md bg-white/5 p-3">
                      <p className="text-[11px] text-white/60">{k}</p>
                      <p className="tabular font-display font-bold">
                        {v} {t('common.g')}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
              <div className="mt-3 grid grid-cols-2 gap-2">
                <div className="bg-surface-2 rounded-md p-3">
                  <p className="text-muted text-xs">{t('onb.bmr')}</p>
                  <p className="tabular font-display font-bold">
                    {result.bmr} {t('common.kcal')}
                  </p>
                </div>
                <div className="bg-surface-2 rounded-md p-3">
                  <p className="text-muted text-xs">{t('onb.tdee')}</p>
                  <p className="tabular font-display font-bold">
                    {result.tdee} {t('common.kcal')}
                  </p>
                </div>
              </div>
            </div>
          )}
        </motion.div>
      </AnimatePresence>

      <div className="safe-bottom bg-bg sticky bottom-0 pt-3 pb-4">
        <Button block loading={save.isPending} onClick={next}>
          {step === 'welcome'
            ? t('onb.start')
            : step === 'result'
              ? t('onb.finish')
              : t('common.next')}
        </Button>
      </div>
    </Page>
  )
}
