import { beforeEach, describe, expect, it } from 'vitest'

import type { HandoffDetail } from '@api/generated/handoff.schemas'
import SenderActions from '@components/SenderActions.vue'
import { useSessionStore } from '@stores/session'
import { detail, mountWithHandoff, resetState, stubFetch } from '@tests/helpers'

beforeEach(() => {
  resetState()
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
    expect(w.find('[data-slot=card]').exists()).toBe(false)
  })
})
