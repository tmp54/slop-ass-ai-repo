import { mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import type { HandoffDetail } from '@api/generated/handoff.schemas'
import { useSessionStore } from '@stores/session'
import { detail, queryPlugin, resetState, settle, stubFetch } from '@tests/helpers'
import HandoffView from '@views/HandoffView.vue'

beforeEach(() => {
  resetState()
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
