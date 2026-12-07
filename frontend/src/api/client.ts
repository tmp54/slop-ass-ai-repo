import { toast } from 'vue-sonner'

import { useSessionStore } from '@stores/session'

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
    public readonly details: unknown = null,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

export function describeError(e: unknown): string {
  if (e instanceof ApiError) {
    if (e.code === 'invalid_transition') {
      return `That action is no longer allowed in the current state. The view has been refreshed. (${e.message})`
    }
    if (e.code === 'ai_unavailable') {
      return `The AI service is unavailable, nothing was changed. Please retry. (${e.message})`
    }
    if (e.code === 'validation_error') {
      return `Please check your input. (${e.message})`
    }
    return e.message
  }
  return e instanceof Error ? e.message : 'Unexpected error'
}

/** A `validation_error`'s messages by field, keyed by the last part of each `details[].loc`; first message wins. */
export function fieldErrors(e: unknown): Record<string, string> {
  const out: Record<string, string> = {}
  const details: Array<unknown> =
    e instanceof ApiError && e.code === 'validation_error' && Array.isArray(e.details) ? e.details : []
  for (const d of details) {
    if (typeof d === 'object' && d !== null && 'loc' in d && Array.isArray(d.loc) && 'msg' in d) {
      const field: unknown = d.loc.at(-1)
      if (typeof field === 'string' && typeof d.msg === 'string') {
        out[field] ??= d.msg
      }
    }
  }
  return out
}

/** Error type orval gives every generated hook: request() always throws ApiError. */
export type ErrorType<_Body> = ApiError

/** orval mutator: every generated call goes through here. Adds the bearer token and maps the backend error shape to ApiError. */
export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  // Read per call so tests can point it elsewhere with vi.stubEnv.
  const baseUrl = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '')
  const headers = new Headers(init.headers)
  const session = useSessionStore()
  const sentAs = session.current
  if (sentAs) {
    headers.set('Authorization', `Bearer ${sentAs.token}`)
  }

  let res: Response
  try {
    res = await fetch(baseUrl + path, { ...init, headers })
  } catch (error) {
    if (init.signal?.aborted) {
      throw error // vue-query cancelled it; not a network failure
    }
    throw new ApiError(0, 'network_error', 'Could not reach the backend. Is it running?')
  }

  if (!res.ok) {
    let code = 'http_error'
    let message = `Request failed (${res.status})`
    let details: unknown = null
    try {
      const data: unknown = await res.json()
      const err: unknown = typeof data === 'object' && data !== null && 'error' in data ? data.error : null
      if (typeof err === 'object' && err !== null) {
        if ('code' in err && typeof err.code === 'string') {
          code = err.code
        }
        if ('message' in err && typeof err.message === 'string') {
          message = err.message
        }
        if ('details' in err) {
          details = err.details ?? null
        }
      }
    } catch {
      /* non-JSON error body */
    }
    // The token was revoked, e.g. by signing out in another tab; the router guard sends the user to sign in.
    // A late reply to a request sent before signing out, or as someone else, must not end the current session.
    if (code === 'unauthenticated' && sentAs && session.current === sentAs) {
      session.signOut()
      toast.info('You were signed out', { description: 'Sign in again to continue.' })
    }
    throw new ApiError(res.status, code, message, details)
  }
  // oxlint-disable-next-line typescript/no-unsafe-type-assertion -- responses are trusted to match the API contract
  return (res.status === 204 ? undefined : await res.json()) as T
}
