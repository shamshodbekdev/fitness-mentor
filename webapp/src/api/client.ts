import { initData } from '@/lib/telegram'
import type { AuthOut } from './types'

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
  ) {
    super(code)
  }
}

let token: string | null = sessionStorage.getItem('fm:token')
let authPromise: Promise<AuthOut> | null = null
let onAuth: ((a: AuthOut) => void) | null = null

export function setAuthListener(fn: (a: AuthOut) => void): void {
  onAuth = fn
}

export async function authenticate(): Promise<AuthOut> {
  if (!authPromise) {
    authPromise = (async () => {
      const res = await fetch('/api/v1/auth/telegram', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ init_data: initData() }),
      })
      const body = (await res.json().catch(() => ({}))) as AuthOut & { error?: string }
      if (!res.ok) throw new ApiError(res.status, body.error ?? 'auth_failed')
      token = body.token
      sessionStorage.setItem('fm:token', token)
      onAuth?.(body)
      return body
    })().finally(() => {
      authPromise = null
    })
  }
  return authPromise
}

export async function api<T>(path: string, init: RequestInit = {}, retry = true): Promise<T> {
  if (!token) await authenticate()
  const res = await fetch(`/api/v1${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token ?? ''}`,
      ...(init.headers ?? {}),
    },
  })
  if (res.status === 401 && retry) {
    token = null
    await authenticate()
    return api<T>(path, init, false)
  }
  if (res.status === 204) return undefined as T
  const body = (await res.json().catch(() => ({}))) as T & { error?: string }
  if (!res.ok) throw new ApiError(res.status, (body as { error?: string }).error ?? 'http_error')
  return body
}

export const post = <T>(path: string, data?: unknown) =>
  api<T>(path, { method: 'POST', body: data === undefined ? undefined : JSON.stringify(data) })
export const put = <T>(path: string, data: unknown) =>
  api<T>(path, { method: 'PUT', body: JSON.stringify(data) })
export const patch = <T>(path: string, data: unknown) =>
  api<T>(path, { method: 'PATCH', body: JSON.stringify(data) })
export const del = <T>(path: string) => api<T>(path, { method: 'DELETE' })
