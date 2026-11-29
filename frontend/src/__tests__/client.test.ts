import { beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError, describeError } from '../api/client'
import { approve, createHandoff, listHandoffs } from '../api/generated/handoff'
import { useSessionStore } from '../stores/session'
import { apiError, detail, jsonResponse, resetState, stubFetch } from './helpers'

beforeEach(() => {
  resetState()
  useSessionStore().setRole('sender')
})

describe('request (orval mutator)', () => {
  it('sends X-Role and the JSON body to the configured base URL', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'http://x/')
    const f = stubFetch({ 'POST /handoffs': jsonResponse(detail(), 201) })
    await createHandoff({ title: 't', notes: 'n', links: ['https://a.b'] })
    const [url, init] = f.mock.calls[0]
    expect(url).toBe('http://x/handoffs')
    expect(init?.method).toBe('POST')
    expect(new Headers(init?.headers).get('X-Role')).toBe('sender')
    expect(new Headers(init?.headers).get('Content-Type')).toBe('application/json')
    expect(init?.body).toBe(JSON.stringify({ title: 't', notes: 'n', links: ['https://a.b'] }))
  })

  it('uses the current role on every request', async () => {
    const f = stubFetch({ 'GET /handoffs': [] })
    await listHandoffs()
    useSessionStore().setRole('receiver')
    await listHandoffs()
    const roles = f.mock.calls.map(([, init]) => new Headers(init?.headers).get('X-Role'))
    expect(roles).toEqual(['sender', 'receiver'])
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
    const err = await createHandoff({ title: '', notes: '', links: [] }).catch((error: unknown) => error)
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

describe('describeError', () => {
  it('explains known codes and handles unknown errors', () => {
    expect(describeError(new ApiError(409, 'invalid_transition', 'x'))).toMatch(/no longer allowed/)
    expect(describeError(new Error('x'))).toBe('x')
    expect(describeError('?')).toBe('Unexpected error')
  })
})
