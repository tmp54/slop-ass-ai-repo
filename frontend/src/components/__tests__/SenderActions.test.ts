import { beforeEach, describe, expect, it } from 'vitest'

import type { HandoffDetail } from '@api/generated/handoff.schemas'
import SenderActions from '@components/SenderActions.vue'
import { detail, mountWithHandoff, resetState, settle, stubFetch } from '@tests/helpers'

beforeEach(() => {
  resetState()
})

function withEvents(events: HandoffDetail['available_events']) {
  const f = stubFetch({ 'GET /handoffs/1': detail({ state: 'receiver_restated', available_events: events }) })
  return { f, mounted: mountWithHandoff(SenderActions) }
}

describe('SenderActions', () => {
  it('offers confirm and revision when restated, but not complete', async () => {
    const { w } = await withEvents(['confirm', 'request_revision']).mounted
    expect(w.find('[data-test=confirm]').exists()).toBe(true)
    expect(w.find('[data-test=complete]').exists()).toBe(false)
  })
  it('requires a comment for revision in its dialog', async () => {
    const { f, mounted } = withEvents(['confirm', 'request_revision'])
    const { w } = await mounted
    await w.get('[data-test=revise]').trigger('click')
    await settle()
    const form = document.body.querySelector('[data-test=revise-form]')
    form?.dispatchEvent(new Event('submit'))
    await settle()
    expect(f.mock.calls.some(([, init]) => init?.method === 'POST')).toBe(false)
    expect(form?.textContent).toContain('Explain what the receiver should correct.')
    w.unmount()
  })
  it('focuses the comment, not its Write tab, when a dialog opens', async () => {
    const { w } = await withEvents(['confirm', 'request_revision']).mounted
    await w.get('[data-test=revise]').trigger('click')
    await settle()
    expect(document.activeElement?.id).toBe('revise-c')
    w.unmount()
  })
  it('renders nothing when no events allow it', async () => {
    const { w } = await withEvents([]).mounted
    expect(w.find('button').exists()).toBe(false)
  })
})
