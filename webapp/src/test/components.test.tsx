import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { LazyMotion, domAnimation } from 'framer-motion'
import type { ReactNode } from 'react'
import { MemoryRouter } from 'react-router-dom'
import type { ExerciseItem } from '@/api/types'
import { ProgressBar, ProgressRing } from '@/components/ui/Progress'
import { Segmented } from '@/components/ui/Segmented'
import { ExerciseRow } from '@/pages/Day'
import { useAppStore } from '@/store/app'

const wrap = (ui: ReactNode) =>
  render(
    <LazyMotion features={domAnimation}>
      <MemoryRouter>{ui}</MemoryRouter>
    </LazyMotion>,
  )

const ex = (over: Partial<ExerciseItem>): ExerciseItem => ({
  id: 1,
  order: 1,
  title: 'Bench press',
  sets: 4,
  reps: '8–10',
  rest_seconds: 120,
  state: 'current',
  lock: null,
  is_free: true,
  duration: 12,
  poster_url: null,
  ...over,
})

describe('progress', () => {
  it('renders ring label and accessible bar value', () => {
    wrap(
      <>
        <ProgressRing value={3} total={12} />
        <ProgressBar value={1} total={4} />
      </>,
    )
    expect(screen.getByText('3/12')).toBeInTheDocument()
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '25')
  })
})

describe('ExerciseRow', () => {
  beforeEach(() => useAppStore.setState({ lang: 'uz' }))

  it('links a playable exercise to the player', () => {
    wrap(<ExerciseRow ex={ex({})} onLocked={() => undefined} />)
    expect(screen.getByRole('link')).toHaveAttribute('href', '/exercise/1')
    expect(screen.getByText('Hozirgi')).toBeInTheDocument()
    expect(screen.getByText(/4 × 8–10/)).toBeInTheDocument()
  })

  it('sends paywall-locked exercises to the paywall', () => {
    wrap(
      <ExerciseRow
        ex={ex({ id: 2, state: 'locked', lock: 'paywall', is_free: false })}
        onLocked={() => undefined}
      />,
    )
    expect(screen.getByRole('link')).toHaveAttribute('href', '/paywall')
  })

  it('explains sequence locks instead of navigating', async () => {
    const onLocked = vi.fn()
    wrap(<ExerciseRow ex={ex({ id: 3, state: 'locked', lock: 'sequence' })} onLocked={onLocked} />)
    expect(screen.queryByRole('link')).toBeNull()
    await userEvent.click(screen.getByRole('button'))
    expect(onLocked).toHaveBeenCalledOnce()
  })
})

describe('Segmented', () => {
  it('reports the chosen option', async () => {
    const onChange = vi.fn()
    wrap(
      <Segmented
        label="Theme"
        value="light"
        options={[
          { value: 'light', label: 'Light' },
          { value: 'dark', label: 'Dark' },
        ]}
        onChange={onChange}
      />,
    )
    expect(screen.getByRole('radio', { name: 'Light' })).toHaveAttribute('aria-checked', 'true')
    await userEvent.click(screen.getByRole('radio', { name: 'Dark' }))
    expect(onChange).toHaveBeenCalledWith('dark')
  })
})
