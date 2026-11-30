import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { getGetHandoffQueryKey } from '@api/generated/handoff'
import { queryClient } from '@api/query'
import { POLL_INTERVAL_MS } from '@composables/useHandoff'
import { useSessionStore } from '@stores/session'
import { apiError, callsTo, detail, mountWithHandoff, resetState, settle, stubFetch } from '@tests/helpers'

const question = { id: 1, text: 'q', answer: null, created_at: '2026-01-01T00:00:00Z', answered_at: null }

beforeEach(() => {
  resetState()
  useSessionStore().setRole('sender')
})
afterEach(() => {
  vi.useRealTimers()
})

describe('useHandoff', () => {
  it('only allows the events and actions the backend offers', async () => {
    stubFetch({ 'GET /handoffs/1': detail() })
    const { handoff } = await mountWithHandoff()
    expect(handoff.can('approve')).toBe(true)
    expect(handoff.can('edit_brief')).toBe(true)
    expect(handoff.can('complete')).toBe(false)
  })

  it('polls the detail and stops when unmounted', async () => {
    vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] })
    const routes: Record<string, unknown> = { 'GET /handoffs/1': detail() }
    const f = stubFetch(routes)
    const { w, handoff } = await mountWithHandoff()
    routes['GET /handoffs/1'] = detail({ state: 'sender_approved' })
    await vi.advanceTimersByTimeAsync(POLL_INTERVAL_MS)
    await settle()
    expect(handoff.detail?.state).toBe('sender_approved')
    const polls = callsTo(f, 'GET /handoffs/1').length
    w.unmount()
    await vi.advanceTimersByTimeAsync(POLL_INTERVAL_MS * 3)
    expect(callsTo(f, 'GET /handoffs/1')).toHaveLength(polls)
  })

  it('puts the handoff a mutation returns in the cache without refetching', async () => {
    const f = stubFetch({
      'GET /handoffs/1': detail(),
      'POST /handoffs/1/approve': detail({ state: 'sender_approved', available_events: [] }),
    })
    const { handoff } = await mountWithHandoff()
    expect(await handoff.approve()).toBe(true)
    expect(handoff.detail?.state).toBe('sender_approved')
    expect(callsTo(f, 'GET /handoffs/1')).toHaveLength(1)
    expect(handoff.busy).toBe(false)
  })

  it('on 409 invalid_transition sets the error and resyncs the detail', async () => {
    const routes: Record<string, unknown> = {
      'GET /handoffs/1': detail(),
      'POST /handoffs/1/approve': apiError(409, 'invalid_transition', 'wrong state'),
    }
    stubFetch(routes)
    const { handoff } = await mountWithHandoff()
    routes['GET /handoffs/1'] = detail({ state: 'sender_approved', available_events: [] })
    expect(await handoff.approve()).toBe(false)
    await settle()
    expect(handoff.errorMessage).toMatch(/no longer allowed/)
    expect(handoff.detail?.state).toBe('sender_approved')
    expect(handoff.busy).toBe(false)
  })

  it('on 409 already_answered sets the error and refetches the original answer', async () => {
    const routes: Record<string, unknown> = {
      'GET /handoffs/1': detail({ questions: [question] }),
      'POST /handoffs/1/questions/1/answer': apiError(409, 'already_answered', 'Question has already been answered'),
    }
    stubFetch(routes)
    const { handoff } = await mountWithHandoff()
    const original = { ...question, answer: 'First answer', answered_at: '2026-01-01T01:00:00Z' }
    routes['GET /handoffs/1'] = detail({ questions: [original] })
    expect(await handoff.answer(1, 'Second answer')).toBe(false)
    await settle()
    expect(handoff.errorMessage).toBe('Question has already been answered')
    expect(handoff.detail?.questions[0]).toEqual(original)
    expect(handoff.busy).toBe(false)
  })

  it('on 502 ai_unavailable flags retry, and the retry clears it', async () => {
    const routes: Record<string, unknown> = {
      'GET /handoffs/1': detail(),
      'POST /handoffs/1/draft': apiError(502, 'ai_unavailable', 'down'),
    }
    stubFetch(routes)
    const { handoff } = await mountWithHandoff()
    expect(await handoff.redraft()).toBe(false)
    expect(handoff.aiUnavailable).toBe(true)
    routes['POST /handoffs/1/draft'] = detail()
    expect(await handoff.redraft()).toBe(true)
    expect(handoff.aiUnavailable).toBe(false)
    expect(handoff.errorMessage).toBeNull()
  })

  it('refetches the detail after asking a question', async () => {
    const routes: Record<string, unknown> = { 'GET /handoffs/1': detail(), 'POST /handoffs/1/questions': question }
    const f = stubFetch(routes)
    const { handoff } = await mountWithHandoff()
    routes['GET /handoffs/1'] = detail({ question_count: 1, questions: [question] })
    expect(await handoff.ask('why?')).toBe(true)
    expect(callsTo(f, 'POST /handoffs/1/questions')[0][1]?.body).toBe(JSON.stringify({ text: 'why?' }))
    expect(handoff.detail?.questions).toHaveLength(1)
  })

  it('drops cached handoffs when the role changes', async () => {
    stubFetch({ 'GET /handoffs/1': detail() })
    await mountWithHandoff()
    expect(queryClient.getQueryData(getGetHandoffQueryKey(1))).toBeDefined()
    useSessionStore().setRole('receiver')
    expect(queryClient.getQueryData(getGetHandoffQueryKey(1))).toBeUndefined()
  })
})
