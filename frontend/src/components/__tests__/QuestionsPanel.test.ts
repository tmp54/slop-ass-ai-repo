import { beforeEach, describe, expect, it } from 'vitest'

import type { HandoffDetail, Question } from '@api/generated/handoff.schemas'
import QuestionsPanel from '@components/QuestionsPanel.vue'
import { useSessionStore } from '@stores/session'
import { callsTo, detail, mountWithHandoff, resetState, settle, stubFetch } from '@tests/helpers'

const answered: Question = {
  id: 1,
  text: 'First?',
  answer: 'Original',
  created_at: '2026-01-01T00:00:00Z',
  answered_at: '2026-01-01T01:00:00Z',
}
const unanswered: Question = {
  id: 2,
  text: 'Second?',
  answer: null,
  created_at: '2026-01-01T00:00:00Z',
  answered_at: null,
}

beforeEach(() => {
  resetState()
  useSessionStore().setRole('sender')
})

function withQuestions(over: Partial<HandoffDetail> = {}) {
  const routes: Record<string, unknown> = {
    'GET /handoffs/1': detail({
      state: 'sender_approved',
      available_events: [],
      available_actions: ['answer_question'],
      questions: [answered, unanswered],
      ...over,
    }),
  }
  return { routes, f: stubFetch(routes), mounted: mountWithHandoff(QuestionsPanel) }
}

const statuses = (w: Awaited<ReturnType<typeof mountWithHandoff>>['w']) =>
  w.findAll('[data-test=question-status]').map((x) => x.text())

describe('QuestionsPanel', () => {
  it('labels both statuses and only offers an answer for unanswered questions', async () => {
    const { w } = await withQuestions().mounted
    expect(statuses(w)).toEqual(['Answered', 'Unanswered'])
    expect(w.find('#ans-1').exists()).toBe(false)
    expect(w.find('#ans-2').exists()).toBe(true)
    expect(w.text()).toContain('Original')
  })

  it('rejects blank answers without calling the API', async () => {
    const { f, mounted } = withQuestions()
    const { w } = await mounted
    await w.get('#ans-2').setValue('  \t ')
    await w.get('button').trigger('click')
    expect(f.mock.calls.some(([, init]) => init?.method === 'POST')).toBe(false)
    expect(w.text()).toContain('Enter an answer.')
  })

  it('sends a trimmed answer and updates its status', async () => {
    const { routes, f, mounted } = withQuestions()
    const { w } = await mounted
    const sent = { ...unanswered, answer: 'Response', answered_at: '2026-01-01T02:00:00Z' }
    routes['POST /handoffs/1/questions/2/answer'] = sent
    routes['GET /handoffs/1'] = detail({ state: 'sender_approved', available_events: [], questions: [answered, sent] })
    await w.get('#ans-2').setValue('  Response  ')
    await w.get('button').trigger('click')
    await settle()
    expect(callsTo(f, 'POST /handoffs/1/questions/2/answer')[0][1]?.body).toBe(JSON.stringify({ answer: 'Response' }))
    expect(w.find('#ans-2').exists()).toBe(false)
    expect(statuses(w)).toEqual(['Answered', 'Answered'])
  })

  it('keeps questions visible without input controls after completion', async () => {
    const { w } = await withQuestions({ state: 'completed', available_actions: [] }).mounted
    expect(w.findAll('[data-test=question]')).toHaveLength(2)
    expect(w.find('textarea').exists()).toBe(false)
    expect(w.find('[data-test=ask]').exists()).toBe(false)
  })
})
