import { mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import type { HandoffDetail } from '../api/generated/handoff.schemas'
import BriefView from '../components/BriefView.vue'
import SenderActions from '../components/SenderActions.vue'
import { useSessionStore } from '../stores/session'
import HandoffView from '../views/HandoffView.vue'
import RolePickerView from '../views/RolePickerView.vue'
import { detail, mountWithHandoff, queryPlugin, resetState, settle, stubFetch } from './helpers'

beforeEach(() => {
  resetState()
})

describe('BriefView', () => {
  it('labels AI output and highlights unfetched links', () => {
    const w = mount(BriefView, { props: { brief: detail().brief! } })
    expect(w.text()).toContain('AI-generated')
    const gaps = w.get('[data-test=gaps]').text()
    expect(gaps).toContain('Link content could not be fetched')
    expect(gaps).toContain('no tests described')
  })

  it('shows edited-by-sender instead of AI label', () => {
    const b = detail().brief!
    const w = mount(BriefView, { props: { brief: { ...b, source: 'sender' } } })
    expect(w.text()).not.toContain('AI-generated')
    expect(w.text()).toContain('Edited by sender')
  })
})

describe('RolePickerView', () => {
  it('stores the chosen role', async () => {
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/', component: RolePickerView },
        { path: '/handoffs', component: { template: '<i/>' } },
      ],
    })
    const w = mount(RolePickerView, { global: { plugins: [router] } })
    await w.get('[data-test=pick-receiver]').trigger('click')
    expect(useSessionStore().role).toBe('receiver')
  })
})

function withEvents(events: HandoffDetail['available_events']) {
  useSessionStore().setRole('sender')
  const f = stubFetch({ 'GET /handoffs/1': detail({ state: 'receiver_restated', available_events: events }) })
  return { f, mounted: mountWithHandoff(SenderActions) }
}

describe('SenderActions', () => {
  it('offers confirm and revision when restated, but not complete', async () => {
    const { w } = await withEvents(['confirm', 'request_revision']).mounted
    expect(w.find('[data-test=confirm]').exists()).toBe(true)
    expect(w.find('[data-test=complete]').exists()).toBe(false)
  })
  it('offers complete as its own step after confirm', async () => {
    const { w } = await withEvents(['complete']).mounted
    expect(w.find('[data-test=complete]').exists()).toBe(true)
    expect(w.find('[data-test=confirm]').exists()).toBe(false)
  })
  it('requires a comment for revision', async () => {
    const { f, mounted } = withEvents(['confirm', 'request_revision'])
    const { w } = await mounted
    await w.get('[data-test=revise]').trigger('click')
    expect(f.mock.calls.some(([, init]) => init?.method === 'POST')).toBe(false)
    expect(w.text()).toContain('Explain what')
  })
  it('renders nothing when no events allow it', async () => {
    const { w } = await withEvents([]).mounted
    expect(w.find('section').exists()).toBe(false)
  })
})

async function render(role: 'sender' | 'receiver', d: HandoffDetail) {
  useSessionStore().setRole(role)
  stubFetch({ 'GET /handoffs/1': d })
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/handoffs', component: { template: '<i/>' } }],
  })
  const w = mount(HandoffView, { props: { id: 1 }, global: { plugins: [router, queryPlugin] } })
  await settle()
  return w
}

describe('HandoffView', () => {
  it('receiver sees a placeholder while brief is null', async () => {
    const w = await render(
      'receiver',
      detail({ state: 'ai_drafted', brief: null, available_events: [], available_actions: [] }),
    )
    expect(w.find('[data-test=brief-pending]').exists()).toBe(true)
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
})
