import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, afterEach, describe, expect, it, vi } from 'vitest'

import { ApiError, setApi } from '../api'
import type { ApiClient } from '../api'
import { useHandoffStore, describeError } from '../stores/handoff'
import { detail, fakeApi, status } from './helpers'

function mockApi(over: Partial<ApiClient> = {}) {
  const api = {
    get: vi.fn(async () => detail()),
    status: vi.fn(async () => status()),
    draft: vi.fn(async () => detail()),
    approve: vi.fn(async () => detail({ state: 'sender_approved', available_events: [] })),
    ask: vi.fn(async () => ({ id: 1, text: 'q', answer: null, created_at: '2026-01-01T00:00:00Z', answered_at: null })),
  }
  setApi(fakeApi({ ...api, ...over }))
  return api
}

beforeEach(() => {
  setActivePinia(createPinia())
  vi.useFakeTimers()
})
afterEach(() => {
  vi.useRealTimers()
  setApi(null)
})

describe('handoff store', () => {
  it('only reports events the backend offers', async () => {
    mockApi()
    const s = useHandoffStore()
    await s.load(1)
    expect(s.can('approve')).toBe(true)
    expect(s.can('complete')).toBe(false)
  })

  it('status events override detail events', async () => {
    const statusMock = vi.fn(async () => status({ available_events: [] }))
    mockApi({ status: statusMock })
    const s = useHandoffStore()
    await s.load(1)
    await s.poll(1) // pollingId not set -> ignored
    s.startPolling(1, 1000)
    await vi.advanceTimersByTimeAsync(1000)
    expect(statusMock).toHaveBeenCalled()
    expect(s.can('approve')).toBe(false)
    s.stopPolling()
  })

  it('polling refetches detail only when something changed', async () => {
    const api = mockApi()
    const s = useHandoffStore()
    await s.load(1)
    s.startPolling(1, 1000)
    await vi.advanceTimersByTimeAsync(1000)
    expect(api.get).toHaveBeenCalledTimes(1) // unchanged
    api.status.mockResolvedValue(status({ state: 'sender_approved', updated_at: '2026-01-02T00:00:00Z' }))
    api.get.mockResolvedValue(detail({ state: 'sender_approved' }))
    await vi.advanceTimersByTimeAsync(1000)
    expect(api.get).toHaveBeenCalledTimes(2)
    expect(s.detail?.state).toBe('sender_approved')
    s.stopPolling()
  })

  it('stops polling on stopPolling', async () => {
    const api = mockApi()
    const s = useHandoffStore()
    s.startPolling(1, 1000)
    s.stopPolling()
    await vi.advanceTimersByTimeAsync(5000)
    expect(api.status).not.toHaveBeenCalled()
  })

  it('on 409 invalid_transition sets error and resyncs detail', async () => {
    const api = mockApi({
      approve: vi.fn(async () => {
        throw new ApiError(409, 'invalid_transition', 'wrong state')
      }),
    })
    const s = useHandoffStore()
    await s.load(1)
    api.get.mockResolvedValue(detail({ state: 'sender_approved', available_events: [] }))
    expect(await s.approve()).toBe(false)
    expect(s.errorMessage).toMatch(/no longer allowed/)
    expect(s.detail?.state).toBe('sender_approved')
    expect(s.busy).toBe(false)
  })

  it('on already_answered immediately fetches the original answer without polling', async () => {
    const conflict = new ApiError(409, 'already_answered', 'Question has already been answered')
    const answer = vi.fn(async () => {
      throw conflict
    })
    const api = mockApi({ answer })
    const s = useHandoffStore()
    await s.load(1)
    const question = {
      id: 1,
      text: 'Why?',
      answer: null,
      created_at: '2026-01-01T00:00:00Z',
      answered_at: null,
    }
    s.detail = detail({ questions: [question] })
    const original = { ...question, answer: 'First answer', answered_at: '2026-01-01T01:00:00Z' }
    api.get.mockResolvedValue(detail({ questions: [original] }))

    expect(await s.answer(1, 'Second answer')).toBe(false)
    expect(answer).toHaveBeenCalledWith(1, 1, 'Second answer')
    expect(api.get).toHaveBeenCalledTimes(2)
    expect(api.status).not.toHaveBeenCalled()
    expect(s.detail?.questions[0]).toEqual(original)
    expect(s.error).toBe(conflict)
    expect(s.busy).toBe(false)
  })

  it('on 502 ai_unavailable flags retry and retry succeeds', async () => {
    const draft = vi
      .fn()
      .mockRejectedValueOnce(new ApiError(502, 'ai_unavailable', 'down'))
      .mockResolvedValueOnce(detail({ state: 'ai_drafted' }))
    mockApi({ draft })
    const s = useHandoffStore()
    await s.load(1)
    expect(await s.redraft()).toBe(false)
    expect(s.aiUnavailable).toBe(true)
    expect(await s.redraft()).toBe(true)
    expect(s.aiUnavailable).toBe(false)
    expect(s.error).toBeNull()
  })

  it('ask refetches detail', async () => {
    const api = mockApi()
    const s = useHandoffStore()
    await s.load(1)
    await s.ask('why?')
    expect(api.ask).toHaveBeenCalledWith(1, 'why?')
    expect(api.get).toHaveBeenCalledTimes(2)
  })

  it('describeError handles unknown errors', () => {
    expect(describeError(new Error('x'))).toBe('x')
    expect(describeError('?')).toBe('Unexpected error')
  })
})
