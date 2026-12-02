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

/** Error type orval gives every generated hook: request() always throws ApiError. */
export type ErrorType<_Body> = ApiError

/** orval mutator: every generated call goes through here. Adds the bearer token and maps the backend error shape to ApiError. */
export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  // Read per call so tests can point it elsewhere with vi.stubEnv.
  const baseUrl = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '')
  const headers = new Headers(init.headers)
  const session = useSessionStore()
  if (session.current) {
    headers.set('Authorization', `Bearer ${session.current.token}`)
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
    if (code === 'unauthenticated') {
      session.signOut() // the token was revoked or is unknown; the router guard sends the user to sign in
    }
    throw new ApiError(res.status, code, message, details)
  }
  // oxlint-disable-next-line typescript/no-unsafe-type-assertion -- responses are trusted to match the API contract
  return (res.status === 204 ? undefined : await res.json()) as T
}
