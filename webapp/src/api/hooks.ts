import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, del, patch, post, put } from './client'
import type {
  Checkout,
  CompleteOut,
  DayDetail,
  ExerciseDetail,
  Farma,
  Goal,
  GoalDetail,
  Lang,
  Me,
  Nutrition,
  PaymentStatus,
  Paywall,
  Profile,
  ProfileIn,
  Program,
  Reminder,
  ShoppingList,
  Stats,
  Supplement,
  Theme,
  WeekDetail,
  WeightLog,
} from './types'

export const qk = {
  me: ['me'] as const,
  goals: ['goals'] as const,
  goal: (slug: string) => ['goal', slug] as const,
  program: (slug: string) => ['program', slug] as const,
  week: (slug: string, w: number) => ['week', slug, w] as const,
  day: (slug: string, w: number, d: number) => ['day', slug, w, d] as const,
  exercise: (id: number) => ['exercise', id] as const,
  nutrition: (slug: string) => ['nutrition', slug] as const,
  shopping: (slug: string) => ['shopping', slug] as const,
  supplements: ['supplements'] as const,
  farma: ['farma'] as const,
  paywall: ['paywall'] as const,
  checkout: ['checkout'] as const,
  paymentStatus: ['payment-status'] as const,
  stats: ['stats'] as const,
  weights: ['weights'] as const,
  reminder: ['reminder'] as const,
}

export const useMe = () => useQuery({ queryKey: qk.me, queryFn: () => api<Me>('/me') })
export const useGoals = () => useQuery({ queryKey: qk.goals, queryFn: () => api<Goal[]>('/goals') })
export const useGoal = (slug: string) =>
  useQuery({ queryKey: qk.goal(slug), queryFn: () => api<GoalDetail>(`/goals/${slug}`) })
export const useProgram = (slug: string) =>
  useQuery({ queryKey: qk.program(slug), queryFn: () => api<Program>(`/programs/${slug}`) })
export const useWeek = (slug: string, w: number) =>
  useQuery({
    queryKey: qk.week(slug, w),
    queryFn: () => api<WeekDetail>(`/programs/${slug}/weeks/${w}`),
  })
export const useDay = (slug: string, w: number, d: number) =>
  useQuery({
    queryKey: qk.day(slug, w, d),
    queryFn: () => api<DayDetail>(`/programs/${slug}/weeks/${w}/days/${d}`),
  })
export const useExercise = (id: number) =>
  useQuery({
    queryKey: qk.exercise(id),
    queryFn: () => api<ExerciseDetail>(`/exercises/${id}`),
    staleTime: 60_000,
    retry: (count, err) => count < 2 && !(err instanceof Error && err.message === 'paywall'),
  })
export const useNutrition = (slug: string) =>
  useQuery({ queryKey: qk.nutrition(slug), queryFn: () => api<Nutrition>(`/nutrition/${slug}`) })
export const useShopping = (slug: string) =>
  useQuery({
    queryKey: qk.shopping(slug),
    queryFn: () => api<ShoppingList>(`/nutrition/${slug}/shopping-list`),
  })
export const useSupplements = () =>
  useQuery({ queryKey: qk.supplements, queryFn: () => api<Supplement[]>('/supplements') })
export const useFarma = () => useQuery({ queryKey: qk.farma, queryFn: () => api<Farma>('/farma') })
export const usePaywall = () =>
  useQuery({ queryKey: qk.paywall, queryFn: () => api<Paywall>('/paywall') })
export const useCheckout = () =>
  useQuery({ queryKey: qk.checkout, queryFn: () => api<Checkout>('/payments/checkout') })
export const usePaymentStatus = (poll: boolean) =>
  useQuery({
    queryKey: qk.paymentStatus,
    queryFn: () => api<PaymentStatus | null>('/payments/status'),
    refetchInterval: poll ? 8000 : false,
  })
export const useStats = () =>
  useQuery({ queryKey: qk.stats, queryFn: () => api<Stats>('/me/stats') })
export const useWeights = () =>
  useQuery({ queryKey: qk.weights, queryFn: () => api<WeightLog[]>('/me/weight-logs') })
export const useReminder = () =>
  useQuery({ queryKey: qk.reminder, queryFn: () => api<Reminder>('/me/reminders') })

export function useUpdateMe() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: { lang?: Lang; theme?: Theme }) => patch<Me>('/me', body),
    onSuccess: (me) => {
      qc.setQueryData(qk.me, me)
      // Localized content must be refetched in the new language.
      void qc.invalidateQueries({ predicate: (q) => q.queryKey[0] !== 'me' })
    },
  })
}

export function useSaveProfile() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: ProfileIn) => put<Profile>('/me/profile', body),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: qk.me })
      void qc.invalidateQueries({ queryKey: qk.weights })
    },
  })
}

/** Mark an exercise done with an optimistic update of the day list. */
export function useCompleteExercise(slug: string, week: number, day: number) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => post<CompleteOut>(`/exercises/${id}/complete`),
    onMutate: async (id) => {
      const key = qk.day(slug, week, day)
      await qc.cancelQueries({ queryKey: key })
      const prev = qc.getQueryData<DayDetail>(key)
      if (prev) {
        let promoted = false
        const exercises = prev.exercises.map((e) => {
          if (e.id === id) return { ...e, state: 'done' as const, lock: null }
          if (!promoted && e.state === 'locked' && e.lock === 'sequence') {
            promoted = true
            return { ...e, state: 'current' as const, lock: null }
          }
          return e
        })
        qc.setQueryData<DayDetail>(key, { ...prev, exercises, done: prev.done + 1 })
      }
      return { prev, key }
    },
    onError: (_err, _id, context) => {
      if (context?.prev) qc.setQueryData(context.key, context.prev)
    },
    onSettled: (_data, _err, id) => {
      void qc.invalidateQueries({ queryKey: ['day', slug] })
      void qc.invalidateQueries({ queryKey: ['week', slug] })
      void qc.invalidateQueries({ queryKey: qk.program(slug) })
      void qc.invalidateQueries({ queryKey: qk.exercise(id) })
      void qc.invalidateQueries({ queryKey: qk.goals })
      void qc.invalidateQueries({ queryKey: qk.stats })
    },
  })
}

export const reportProgress = (id: number, watched_pct: number) =>
  post<CompleteOut>(`/exercises/${id}/progress`, { watched_pct })

export function useAddWeight() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (weight_kg: number) => post<WeightLog>('/me/weight-logs', { weight_kg }),
    onSuccess: () => void qc.invalidateQueries({ queryKey: qk.weights }),
  })
}

export function useDeleteWeight() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => del<null>(`/me/weight-logs/${id}`),
    onSuccess: () => void qc.invalidateQueries({ queryKey: qk.weights }),
  })
}

export function useSaveReminder() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (r: Reminder) => put<Reminder>('/me/reminders', r),
    onMutate: (r) => qc.setQueryData(qk.reminder, r),
  })
}

export const trackEvent = (step: 'app_open' | 'paywall') => post<null>('/events', { step })
