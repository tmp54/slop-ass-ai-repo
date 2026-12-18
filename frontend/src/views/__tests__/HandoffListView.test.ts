import { beforeEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import type { HandoffState } from '@api/generated/handoff.schemas'
import { apiError, mountInApp, resetState, settle, stubFetch } from '@tests/helpers'
import HandoffListView from '@views/HandoffListView.vue'

const summary = (id: number, state: HandoffState, over: Record<string, unknown> = {}) => ({
  id,
  title: `H${id}`,
  state,
  question_count: 0,
  unanswered_count: 0,
  last_event: null,
  last_actor: null,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
  role: 'sender',
  sender: 'alice',
  receiver: 'bob',
  ...over,
})

beforeEach(() => {
  resetState()
})

async function render(role: 'sender' | 'receiver', list: unknown) {
  const routes: Record<string, unknown> = {
    'GET /handoffs': Array.isArray(list) ? list.map((h: object) => ({ ...h, role })) : list,
  }
  const f = stubFetch(routes)
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:p(.*)*', component: { template: '<i/>' } }],
  })
  const w = mountInApp(HandoffListView, { plugins: [router] })
  await settle()
  return { w, routes, f }
}

// The action line and the last step sit in separate spans with a decorative dot between them
const next = (w: Awaited<ReturnType<typeof render>>['w']) =>
  w.findAll('[data-test=next]').map((n) => n.text().replace('·', ' ').replaceAll(/\s+/g, ' '))
const headings = (w: Awaited<ReturnType<typeof render>>['w']) => w.findAll('section h2').map((h) => h.text())

describe('HandoffListView', () => {
  it('groups handoffs by whose turn it is for the current role', async () => {
    const list = [summary(1, 'ai_drafted'), summary(2, 'sender_approved'), summary(3, 'completed')]
    const { w } = await render('sender', list)
    expect(headings(w)).toEqual(['Your turn (1)', 'Waiting on the other side (1)', 'Completed (1)'])
    const [mine, , done] = w.findAll('section')
    expect(mine.find('[role=img]').attributes('aria-label')).toBe('Step 2 of 5')
    expect(done.find('[role=img]').exists()).toBe(false) // a completed handoff shows only its badge
    w.unmount()
    resetState()
    const { w: w2 } = await render('receiver', list)
    expect(headings(w2)[0]).toBe('Your turn (1)')
    expect(w2.get('section').text()).toContain('H2')
  })

  it('shows who is on the other side of each handoff, between separators', async () => {
    const { w } = await render('sender', [{ ...summary(1, 'ai_drafted'), question_count: 2 }])
    const parts = (w2: typeof w) =>
      w2
        .get('[data-slot=item-description]')
        .element.textContent?.split('·')
        .map((s) => s.trim().replaceAll(/\s+/g, ' '))
    expect(parts(w)).toEqual(['#1', 'To @bob', '2 questions', expect.stringMatching(/^Updated /)])
    w.unmount()
    resetState()
    const { w: w2 } = await render('receiver', [summary(1, 'ai_drafted')])
    expect(parts(w2)).toEqual(['#1', 'From @alice', expect.stringMatching(/^Updated /)]) // no questions, no extra dot
  })

  it('counts a sender with an unanswered question as their turn, and says how many', async () => {
    const waiting = summary(1, 'sender_approved', { question_count: 3, unanswered_count: 2 })
    const { w } = await render('sender', [waiting, summary(2, 'sender_approved', { question_count: 1 })])
    expect(headings(w)).toEqual(['Your turn (1)', 'Waiting on the other side (1)'])
    const [mine, other] = w.findAll('section')
    expect(mine.get('[data-test=next]').text()).toContain('Answer 2 questions')
    expect(mine.get('[data-test=unanswered]').text()).toBe('(2 unanswered)')
    expect(other.get('[data-test=next]').text()).toContain('Waiting for @bob to restate')
    expect(other.find('[data-test=unanswered]').exists()).toBe(false)
  })

  it('shows what to do next and who made the last change', async () => {
    const asSender = [summary(1, 'ai_drafted', { last_event: 'draft', last_actor: 'ai' })]
    const { w } = await render('sender', asSender)
    expect(next(w)).toEqual(['Review the AI draft Last: AI drafted the brief'])
    w.unmount()
    resetState()
    const revised = summary(2, 'sender_approved', { last_event: 'request_revision', last_actor: 'sender' })
    const { w: w2 } = await render('receiver', [revised, summary(3, 'ai_drafted')])
    expect(next(w2)).toEqual([
      'Revise your restatement Last: @alice requested a revision',
      'Waiting for @alice to approve the brief',
    ])
    w2.unmount()
    resetState()
    const { w: w3 } = await render('sender', [summary(4, 'completed', { last_event: 'confirm', last_actor: 'sender' })])
    expect(next(w3)).toEqual(['Last: you confirmed the restatement and completed the handoff']) // nothing left to do
  })

  it('does not warn about unanswered questions on a completed handoff', async () => {
    // The sender can confirm with a question still open, and after that nobody can answer it
    const done = summary(1, 'completed', { question_count: 1, unanswered_count: 1 })
    const { w } = await render('sender', [done])
    expect(w.text()).toContain('1 question')
    expect(w.find('[data-test=unanswered]').exists()).toBe(false)
  })

  it('lists the newest activity first inside each group', async () => {
    const list = [
      summary(1, 'ai_drafted', { updated_at: '2026-01-01T00:00:00Z' }),
      summary(2, 'ai_drafted', { updated_at: '2026-01-03T00:00:00Z' }),
      summary(3, 'ai_drafted', { updated_at: '2026-01-02T00:00:00Z' }),
    ]
    const { w } = await render('sender', list)
    expect(w.findAll('section li a').map((a) => a.text().slice(0, 2))).toEqual(['H2', 'H3', 'H1'])
  })

  it('filters by what waits on me, what is in progress and what is done', async () => {
    const list = [
      summary(1, 'ai_drafted'), // mine
      summary(2, 'sender_approved'), // the receiver's turn
      summary(3, 'completed'),
    ]
    const { w } = await render('sender', list)
    const label = (key: string) => w.get(`[data-test=filter-${key}]`).text().replaceAll(/\s+/g, ' ')
    expect(['all', 'mine', 'open', 'done'].map(label)).toEqual([
      'All 3',
      'Waiting for me 1',
      'In progress 2',
      'Completed 1',
    ])
    expect(w.get('[data-test=filter-all]').attributes('aria-pressed')).toBe('true')

    await w.get('[data-test=filter-mine]').trigger('click')
    expect(headings(w)).toEqual(['Your turn (1)'])
    expect(w.get('[data-test=filter-mine]').attributes('aria-pressed')).toBe('true')
    await w.get('[data-test=filter-open]').trigger('click')
    expect(headings(w)).toEqual(['Your turn (1)', 'Waiting on the other side (1)'])
    await w.get('[data-test=filter-done]').trigger('click')
    expect(headings(w)).toEqual(['Completed (1)'])
    await w.get('[data-test=filter-all]').trigger('click')
    expect(headings(w)).toHaveLength(3)
  })

  it('says so when a filter matches nothing, and offers to show everything again', async () => {
    const { w } = await render('sender', [summary(1, 'completed')])
    await w.get('[data-test=filter-mine]').trigger('click')
    expect(w.find('section').exists()).toBe(false)
    expect(w.get('[data-test=no-match]').text()).toContain('Nothing matches this filter')
    await w.get('[data-test=no-match] button').trigger('click')
    expect(headings(w)).toEqual(['Completed (1)'])
  })

  it('shows a role-aware empty state', async () => {
    const { w } = await render('sender', [])
    expect(w.get('[data-test=empty]').text()).toContain('Create your first handoff')
    w.unmount()
    resetState()
    const { w: w2 } = await render('receiver', [])
    expect(w2.get('[data-test=empty]').text()).toContain('Handoffs sent to you show up here too')
  })

  it('shows an offline error with retry, then the list once the backend answers', async () => {
    const routes: Record<string, unknown> = {}
    stubFetch(routes).mockRejectedValueOnce(new TypeError('Failed to fetch')) // fetch itself rejects when offline
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: '/:p(.*)*', component: { template: '<i/>' } }],
    })
    const w = mountInApp(HandoffListView, { plugins: [router] })
    await settle()
    expect(w.get('[data-test=error-state]').text()).toContain('Can’t reach the server')
    routes['GET /handoffs'] = [summary(1, 'ai_drafted')]
    await w.get('[data-test=retry]').trigger('click')
    await settle()
    expect(w.find('[data-test=error-state]').exists()).toBe(false)
    expect(w.text()).toContain('H1')
  })

  it('keeps the old list and warns when a refresh fails', async () => {
    const { w, routes } = await render('sender', [summary(1, 'ai_drafted')])
    routes['GET /handoffs'] = apiError(500, 'internal', 'boom')
    await w.get('[aria-label="Refresh list"]').trigger('click')
    await settle()
    expect(w.get('[data-test=error]').text()).toContain('Couldn’t refresh the list')
    expect(w.text()).toContain('H1')
  })
})
