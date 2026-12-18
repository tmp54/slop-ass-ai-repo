import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import type { HandoffDetail } from '@api/generated/handoff.schemas'
import { queryClient } from '@api/query'
import { useSessionStore } from '@stores/session'
import { apiError, callsTo, detail, mountInApp, resetState, settle, stubFetch } from '@tests/helpers'
import HandoffView from '@views/HandoffView.vue'

const { toast } = vi.hoisted(() => ({ toast: { info: vi.fn(), success: vi.fn(), error: vi.fn() } }))
vi.mock('vue-sonner', () => ({ toast }))

beforeEach(() => {
  resetState()
  vi.clearAllMocks()
})

async function render(role: 'sender' | 'receiver', d: HandoffDetail | Response, routes: Record<string, unknown> = {}) {
  routes['GET /handoffs/1'] = d instanceof Response ? d : { ...d, role }
  stubFetch(routes)
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/handoffs', component: { template: '<i/>' } }],
  })
  const w = mountInApp(HandoffView, { props: { id: 1 }, plugins: [router] })
  await settle()
  return w
}

describe('HandoffView', () => {
  it('names the person on the other side, and who did what in the history', async () => {
    const at = '2026-01-01T00:00:00Z'
    const transitions = [
      { event: 'submit', from_state: null, to_state: 'submitted', actor: 'sender', created_at: at },
      { event: 'draft', from_state: 'submitted', to_state: 'ai_drafted', actor: 'ai', created_at: at },
    ] as const
    const w = await render('sender', detail({ transitions: [...transitions] }))
    expect(w.get('[data-test=participants]').text()).toBe('To @bob')
    const history = (w2: typeof w) =>
      w2
        .get('[aria-labelledby=hist-h]')
        .findAll('li p')
        .map((p) => p.text())
    expect(history(w)).toEqual(['You submitted the handoff', 'AI drafted the brief'])
    expect(w.get('#notes-h').text()).toBe('Your notes')
    w.unmount()
    resetState()
    const w2 = await render(
      'receiver',
      detail({ state: 'sender_approved', available_events: [], available_actions: [], transitions: [...transitions] }),
    )
    expect(w2.get('[data-test=participants]').text()).toBe('From @alice')
    expect(history(w2)).toEqual(['@alice submitted the handoff', 'AI drafted the brief'])
    expect(w2.get('#notes-h').text()).toBe('@alice’s notes')
    w2.unmount()
  })

  it('receiver sees a placeholder and no notes before approval', async () => {
    const w = await render(
      'receiver',
      detail({ state: 'ai_drafted', brief: null, notes: null, available_events: [], available_actions: [] }),
    )
    expect(w.find('[data-test=brief-pending]').exists()).toBe(true)
    expect(w.find('#notes-h').exists()).toBe(false)
    w.unmount()
  })

  it('sender can approve in ai_drafted and approve button follows available_events', async () => {
    const w = await render('sender', detail())
    expect(w.get('[data-test=approve]').attributes('disabled')).toBeUndefined()
    w.unmount()
    resetState()
    const w2 = await render('sender', detail({ available_events: [] }))
    expect(w2.get('[data-test=approve]').attributes('disabled')).toBeDefined()
    w2.unmount()
  })

  it('receiver can restate and ask when allowed', async () => {
    const w = await render(
      'receiver',
      detail({ state: 'sender_approved', available_events: ['restate'], available_actions: ['ask_question'] }),
    )
    expect(w.find('[data-test=restate]').exists()).toBe(true)
    expect(w.find('[data-test=ask]').exists()).toBe(true)
    w.unmount()
  })

  it('sender sees retry when the draft is missing', async () => {
    const w = await render('sender', detail({ state: 'submitted', brief: null, available_events: ['draft'] }))
    expect(w.find('[data-test=draft-missing]').exists()).toBe(true)
    w.unmount()
  })

  it('shows not found with a way back', async () => {
    const w = await render('sender', apiError(404, 'not_found', 'Handoff 1 not found'))
    expect(w.get('[data-test=error-state]').text()).toContain('This handoff doesn’t exist')
    expect(w.find('a[href="/handoffs"]').exists()).toBe(true)
    w.unmount()
  })

  it('approves only after the confirmation dialog', async () => {
    const routes: Record<string, unknown> = {
      'POST /handoffs/1/approve': detail({ state: 'sender_approved', available_events: [] }),
    }
    const w = await render('sender', detail(), routes)
    const f = vi.mocked(fetch)
    await w.get('[data-test=approve]').trigger('click')
    await settle()
    expect(callsTo(f, 'POST /handoffs/1/approve')).toHaveLength(0)
    document.body.querySelector<HTMLElement>('[data-test=confirm-dialog]')?.click()
    await settle()
    expect(callsTo(f, 'POST /handoffs/1/approve')).toHaveLength(1)
    expect(toast.success).toHaveBeenCalledWith('Brief approved and shared with @bob')
    w.unmount()
  })

  it('notifies the viewer when the other side moves the handoff on', async () => {
    const submit = {
      event: 'submit',
      from_state: null,
      to_state: 'submitted',
      actor: 'sender',
      created_at: '2026-01-01T00:00:00Z',
    } as const
    const restate = {
      event: 'restate',
      from_state: 'sender_approved',
      to_state: 'receiver_restated',
      actor: 'receiver',
      created_at: '2026-01-01T00:00:00Z',
    } as const
    const routes: Record<string, unknown> = {}
    const w = await render('sender', detail({ state: 'sender_approved', transitions: [submit] }), routes)
    routes['GET /handoffs/1'] = detail({ state: 'receiver_restated', transitions: [submit, restate] })
    await queryClient.refetchQueries()
    await settle()
    expect(toast.info).toHaveBeenCalledWith('@bob restated the next steps')
    w.unmount()
  })

  const restatement = {
    id: 1,
    brief_version: 1,
    text: 'I will add retries',
    misunderstandings: [],
    created_at: '2026-01-01T00:00:00Z',
  }

  it('puts the restatement beside the brief and completes the handoff by confirming', async () => {
    const restated = detail({
      state: 'receiver_restated',
      restatements: [restatement],
      available_events: ['confirm', 'request_revision'],
      available_actions: [],
    })
    const routes: Record<string, unknown> = {
      'POST /handoffs/1/confirm': detail({ state: 'completed', available_events: [], available_actions: [] }),
    }
    const w = await render('sender', restated, routes)
    const compare = w.get('[data-test=compare]')
    expect(compare.find('#brief-h').exists()).toBe(true)
    expect(compare.get('[data-test=restatement]').text()).toContain('I will add retries')
    expect(w.get('[data-test=next-step]').find('[data-test=confirm]').exists()).toBe(true)

    await w.get('[data-test=confirm]').trigger('click')
    await settle()
    expect(document.body.querySelector('[data-test=finalize-note]')?.textContent).toContain(
      'Confirming also completes the handoff',
    )
    document.body.querySelector('[data-test=confirm-form]')?.dispatchEvent(new Event('submit'))
    await settle()
    const f = vi.mocked(fetch)
    expect(callsTo(f, 'POST /handoffs/1/confirm')).toHaveLength(1)
    expect(toast.success).toHaveBeenCalledWith('Handoff completed')
    expect(w.find('[data-test=next-step]').exists()).toBe(false)
    w.unmount()
  })

  it('shows the loading state, not the old user’s data, while switching user', async () => {
    const routes: Record<string, unknown> = {}
    const w = await render('sender', detail(), routes)
    expect(w.find('#brief-h').exists()).toBe(true)
    routes['GET /handoffs/1'] = detail({ role: 'receiver', brief: null, available_events: [], available_actions: [] })
    useSessionStore().signIn({ username: 'bob', token: 't2' })
    await w.vm.$nextTick()
    expect(w.find('[aria-busy=true]').exists()).toBe(true)
    expect(w.find('#brief-h').exists()).toBe(false)
    await settle()
    expect(w.find('[data-test=brief-pending]').exists()).toBe(true)
    w.unmount()
  })

  it('scrolls the restatement form into view and focuses it from the banner', async () => {
    const scrollIntoView = vi.fn()
    HTMLElement.prototype.scrollIntoView = scrollIntoView // jsdom has no layout, so no scrollIntoView
    vi.stubGlobal('matchMedia', () => ({ matches: false }))
    const w = await render(
      'receiver',
      detail({ state: 'sender_approved', available_events: ['restate'], available_actions: ['ask_question'] }),
    )
    document.body.append(w.element) // focus() needs the element in the document
    const button = w
      .get('[data-test=next-step]')
      .findAll('button')
      .find((b) => b.text() === 'Write your restatement')
    await button?.trigger('click')
    expect(scrollIntoView).toHaveBeenCalledWith({ behavior: 'smooth', block: 'start' })
    expect(document.activeElement?.id).toBe('restate-text')
    w.unmount()
  })

  it('shows a completed handoff with a badge instead of the stepper and banner', async () => {
    const w = await render('receiver', detail({ state: 'completed', available_events: [], available_actions: [] }))
    expect(w.get('[data-test=state]').text()).toBe('Completed')
    expect(w.find('nav[aria-label="Handoff progress"]').exists()).toBe(false)
    expect(w.find('[data-test=next-step]').exists()).toBe(false)
    w.unmount()
  })

  it('keeps the sender’s edits in the brief editor when saving fails', async () => {
    const w = await render('sender', detail(), { 'PUT /handoffs/1/brief': apiError(500, 'internal_error') })
    await w.get('[data-test=edit]').trigger('click')
    await settle()
    await w.get('#b-progress').setValue('My unsaved correction')
    await w.get('form').trigger('submit')
    await settle()
    expect(w.get<HTMLTextAreaElement>('#b-progress').element.value).toBe('My unsaved correction')
    w.unmount()
  })
})
