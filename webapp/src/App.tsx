import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { domAnimation, LazyMotion } from 'framer-motion'
import { lazy, Suspense, useEffect } from 'react'
import { BrowserRouter, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { useMe } from '@/api/hooks'
import { ApiError } from '@/api/client'
import { AuthGate } from '@/components/layout/AuthGate'
import { BottomNav } from '@/components/layout/BottomNav'
import { ThemeSync } from '@/components/layout/ThemeSync'
import { ListSkeleton } from '@/components/ui/Skeleton'
import { Toaster } from '@/components/ui/Toast'
import { useBackButtonSync } from '@/hooks/telegram'
import { cloudGet } from '@/lib/telegram'
import HomePage from '@/pages/Home'

const Onboarding = lazy(() => import('@/pages/Onboarding'))
const GoalPage = lazy(() => import('@/pages/Goal'))
const ProgramPage = lazy(() => import('@/pages/Program'))
const WeekPage = lazy(() => import('@/pages/Week'))
const DayPage = lazy(() => import('@/pages/Day'))
const ExercisePage = lazy(() => import('@/pages/Exercise'))
const NutritionPage = lazy(() => import('@/pages/Nutrition'))
const ShoppingPage = lazy(() => import('@/pages/Shopping'))
const SupplementsPage = lazy(() => import('@/pages/Supplements'))
const FarmaPage = lazy(() => import('@/pages/Farma'))
const PaywallPage = lazy(() => import('@/pages/Paywall'))
const PaymentPage = lazy(() => import('@/pages/Payment'))
const ProfilePage = lazy(() => import('@/pages/Profile'))

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      gcTime: 5 * 60_000,
      refetchOnWindowFocus: false,
      retry: (count, err) => count < 2 && !(err instanceof ApiError && err.status < 500),
    },
  },
})

function OnboardingRedirect() {
  const { data: me } = useMe()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  useEffect(() => {
    if (!me || me.onboarded || pathname !== '/') return
    void cloudGet('onboarding_skipped').then((skipped) => {
      if (!skipped) navigate('/onboarding')
    })
    // Only on first landing.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [me?.onboarded])
  return null
}

function Shell() {
  useBackButtonSync()
  return (
    <>
      <OnboardingRedirect />
      <Suspense
        fallback={
          <div className="safe-top mx-auto max-w-xl px-4 pt-6">
            <ListSkeleton rows={5} />
          </div>
        }
      >
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/onboarding" element={<Onboarding />} />
          <Route path="/goal/:slug" element={<GoalPage />} />
          <Route path="/goal/:slug/program" element={<ProgramPage />} />
          <Route path="/goal/:slug/week/:week" element={<WeekPage />} />
          <Route path="/goal/:slug/week/:week/day/:day" element={<DayPage />} />
          <Route path="/exercise/:id" element={<ExercisePage />} />
          <Route path="/goal/:slug/nutrition" element={<NutritionPage />} />
          <Route path="/goal/:slug/shopping" element={<ShoppingPage />} />
          <Route path="/supplements" element={<SupplementsPage />} />
          <Route path="/farma" element={<FarmaPage />} />
          <Route path="/paywall" element={<PaywallPage />} />
          <Route path="/payment" element={<PaymentPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
      <BottomNav />
    </>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <LazyMotion features={domAnimation} strict>
        <ThemeSync />
        <Toaster />
        <BrowserRouter>
          <AuthGate>
            <Shell />
          </AuthGate>
        </BrowserRouter>
      </LazyMotion>
    </QueryClientProvider>
  )
}
