import { beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError, describeError, fieldErrors } from '@api/client'
import { approve, createHandoff, listHandoffs } from '@api/generated/handoff'
import { useSessionStore } from '@stores/session'
import { apiError, detail, jsonResponse, resetState, stubFetch } from '@tests/helpers'

const { toast } = vi.hoisted(() => ({ toast: { info: vi.fn() } }))
vi.mock('vue-sonner', () => ({ toast }))

beforeEach(() => {
  resetState()
  vi.clearAllMocks()
})

describe('request (orval mutator)', () => {
  it('sends the bearer token and the JSON body to the configured base URL', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'http://x/')
    const f = stubFetch({ 'POST /handoffs': jsonResponse(detail(), 201) })
    await createHandoff({ receiver: 'bob', title: 't', notes: 'n', links: ['https://a.b'] })
    const [url, init] = f.mock.calls[0]
    expect(url).toBe('http://x/handoffs')
    expect(init?.method).toBe('POST')
    expect(new Headers(init?.headers).get('Authorization')).toBe('Bearer t')
    expect(new Headers(init?.headers).get('Content-Type')).toBe('application/json')
    expect(init?.body).toBe(JSON.stringify({ receiver: 'bob', title: 't', notes: 'n', links: ['https://a.b'] }))
  })

  it('uses the current token on every request', async () => {
    const f = stubFetch({ 'GET /handoffs': [] })
    await listHandoffs()
    useSessionStore().signIn({ username: 'bob', token: 't2' })
    await listHandoffs()
    const auth = f.mock.calls.map(([, init]) => new Headers(init?.headers).get('Authorization'))
    expect(auth).toEqual(['Bearer t', 'Bearer t2'])
  })

  it('signs the user out and says so when the backend rejects the token', async () => {
    stubFetch({ 'GET /handoffs': apiError(401, 'unauthenticated') })
    await expect(listHandoffs()).rejects.toMatchObject({ status: 401 })
    expect(useSessionStore().current).toBeNull()
    expect(toast.info).toHaveBeenCalledWith('You were signed out', expect.anything())
  })

  it('keeps a newer session when a reply sent with an older token comes back rejected', async () => {
    const reply = Promise.withResolvers<Response>()
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => reply.promise),
    )
    const pending = listHandoffs().catch(() => undefined)
    useSessionStore().signIn({ username: 'bob', token: 't2' })
    reply.resolve(apiError(401, 'unauthenticated'))
    await pending
    expect(useSessionStore().current?.username).toBe('bob')
    expect(toast.info).not.toHaveBeenCalled()
  })

  it('parses the contract error format into ApiError', async () => {
    stubFetch({ 'POST /handoffs/1/approve': apiError(409, 'invalid_transition', 'wrong state') })
    const err = await approve(1).catch((error: unknown) => error)
    expect(err).toBeInstanceOf(ApiError)
    expect(err).toMatchObject({ status: 409, code: 'invalid_transition', message: 'wrong state' })
  })

  it('keeps validation details', async () => {
    stubFetch({
      'POST /handoffs': jsonResponse(
        { error: { code: 'validation_error', message: 'bad', details: [{ loc: ['body'] }] } },
        422,
      ),
    })
    const err = await createHandoff({ receiver: '', title: '', notes: '', links: [] }).catch((error: unknown) => error)
    expect(err).toHaveProperty('details', [{ loc: ['body'] }])
  })

  it('handles non-JSON errors and network failures', async () => {
    stubFetch({ 'GET /handoffs': new Response('boom', { status: 500 }) })
    expect(await listHandoffs().catch((error: unknown) => error)).toMatchObject({ status: 500, code: 'http_error' })
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => {
        throw new TypeError('fail')
      }),
    )
    expect(await listHandoffs().catch((error: unknown) => error)).toMatchObject({ status: 0, code: 'network_error' })
  })

  it('lets a cancelled request reject as an abort, not a network error', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => {
        throw new DOMException('aborted', 'AbortError')
      }),
    )
    const controller = new AbortController()
    controller.abort()
    const err = await listHandoffs({ signal: controller.signal }).catch((error: unknown) => error)
    expect(err).not.toBeInstanceOf(ApiError)
  })
})

describe('fieldErrors', () => {
  it('keys the first message per field by the end of its loc, ignoring malformed details', () => {
    const details = [
      { loc: ['body', 'username'], msg: 'first' },
      { loc: ['body', 'username'], msg: 'second' },
      { loc: ['body', 'password'], msg: 'short' },
      { loc: 'body', msg: 'no list' },
      'junk',
    ]
    expect(fieldErrors(new ApiError(422, 'validation_error', 'x', details))).toEqual({
      username: 'first',
      password: 'short',
    })
    expect(fieldErrors(new ApiError(409, 'username_taken', 'x', details))).toEqual({})
    expect(fieldErrors(null)).toEqual({})
  })
})

describe('describeError', () => {
  it('explains known codes and handles unknown errors', () => {
    expect(describeError(new ApiError(409, 'invalid_transition', 'x'))).toMatch(/no longer allowed/)
    expect(describeError(new Error('x'))).toBe('x')
    expect(describeError('?')).toBe('Unexpected error')
  })
})
