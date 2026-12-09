export type Lang = 'uz' | 'ru'
export type Theme = 'system' | 'light' | 'dark'
export type ExState = 'done' | 'current' | 'locked'
export type LockReason = 'paywall' | 'sequence' | 'week' | null

export interface Profile {
  goal_slug: string | null
  sex: 'male' | 'female' | null
  age: number | null
  height_cm: number | null
  weight_kg: number | null
  activity: string | null
  experience: string | null
  bmr: number | null
  tdee: number | null
  target_kcal: number | null
  protein_g: number | null
  fat_g: number | null
  carbs_g: number | null
  onboarded_at: string | null
}

export interface Me {
  id: number
  tg_id: number
  first_name: string
  username: string | null
  /** Our signed avatar URL; null when the user is known to have no Telegram photo. */
  avatar_url: string | null
  lang: Lang
  theme: Theme
  has_access: boolean
  onboarded: boolean
  profile: Profile | null
  app_name: string
  payment_mode: 'demo' | 'live'
  bot_username: string
}

export interface AuthOut {
  token: string
  expires_in: number
  me: Me
}

export interface Progress {
  done: number
  total: number
}

export interface Goal {
  slug: string
  kind: 'program' | 'farma'
  title: string
  subtitle: string
  locked: boolean
  progress: Progress | null
}

export interface GoalDetail extends Goal {
  sections: {
    key: 'workout' | 'nutrition' | 'supplements'
    locked: boolean
    progress: Progress | null
  }[]
}

export interface WeekSummary {
  id: number
  number: number
  title: string
  open: boolean
  lock: LockReason
  done: number
  total: number
}

export interface Program {
  goal: string
  title: string
  description: string
  done: number
  total: number
  has_access: boolean
  weeks: WeekSummary[]
}

export type DaySummary = WeekSummary

export interface WeekDetail extends WeekSummary {
  goal: string
  days: DaySummary[]
}

export interface ExerciseItem {
  id: number
  order: number
  title: string
  sets: number
  reps: string
  rest_seconds: number
  state: ExState
  lock: LockReason
  is_free: boolean
  duration: number | null
  poster_url: string | null
}

export interface DayDetail extends DaySummary {
  goal: string
  week_id: number
  week_number: number
  exercises: ExerciseItem[]
}

export interface Video {
  url: string
  poster_url: string | null
  duration: number
  expires_at: number
}

export interface ExerciseDetail extends ExerciseItem {
  description: string
  goal: string
  day_id: number
  day_number: number
  week_id: number
  week_number: number
  prev_id: number | null
  next_id: number | null
  video: Video | null
  watched_pct: number
}

export interface CompleteOut {
  exercise_id: number
  state: ExState
  day_complete: boolean
  week_complete: boolean
  program_complete: boolean
  next_exercise_id: number | null
}

export interface Macros {
  kcal: number
  protein: number
  fat: number
  carbs: number
}

export interface MealItem {
  food: string
  grams: number
  kcal: number
  protein: number
  fat: number
  carbs: number
}

export interface Meal {
  id: number
  name: string
  time: string
  totals: Macros
  items: MealItem[]
  alternatives: Meal[]
}

export interface Nutrition {
  goal: string
  title: string
  description: string
  target_kcal: number
  locked: boolean
  days: { number: number; totals: Macros; meals: Meal[] }[]
}

export interface ShoppingList {
  goal: string
  locked: boolean
  items: { food: string; grams: number }[]
}

export interface Supplement {
  slug: string
  icon: string
  title: string
  what: string
  when: string
  dose: string
  notes: string
}

export interface Farma {
  locked: boolean
  sections: {
    section: 'mass' | 'loss' | 'pkt'
    tiers: { tier: 'premium' | 'economy'; title: string; published: boolean; body: string | null }[]
  }[]
}

export interface PaymentStatus {
  id: number
  status: 'pending' | 'approved' | 'rejected' | 'cancelled'
  amount: number
  created_at: string
  decided_at: string | null
  reject_reason: string | null
}

export interface Paywall {
  price: number
  old_price: number | null
  currency: string
  has_access: boolean
  demo: boolean
}

export interface Checkout {
  price: number
  currency: string
  demo: boolean
  has_access: boolean
  cards: { brand: string; number: string; holder: string }[]
  note: string
  receipt_link: string
  payment: PaymentStatus | null
}

export interface Stats {
  workouts_done: number
  exercises_done: number
  streak: number
  active_days: number
  goals: Record<string, Progress>
}

export interface WeightLog {
  id: number
  weight_kg: number
  logged_on: string
}

export interface Reminder {
  enabled: boolean
  time: string
  days_mask: number
}

export interface ProfileIn {
  goal: 'mass' | 'loss'
  sex: 'male' | 'female'
  age: number
  height_cm: number
  weight_kg: number
  activity: 'sedentary' | 'light' | 'moderate' | 'active' | 'very_active'
  experience: 'beginner' | 'intermediate' | 'advanced'
}
