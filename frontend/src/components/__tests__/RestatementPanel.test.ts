import { beforeEach, describe, expect, it } from 'vitest'

import RestatementPanel from '@components/RestatementPanel.vue'
import { detail, mountWithHandoff, resetState, stubFetch } from '@tests/helpers'

const at = '2026-01-01T00:00:00Z'

beforeEach(() => {
  resetState()
})

describe('RestatementPanel', () => {
  it('shows attempts newest first with the sender’s revision comment', async () => {
    stubFetch({
      'GET /handoffs/1': detail({
        role: 'receiver',
        state: 'sender_approved',
        available_events: ['restate'],
        restatements: [
          { id: 1, brief_version: 1, text: 'First try', misunderstandings: ['Skips tests'], created_at: at },
        ],
        confirmations: [
          { id: 1, restatement_id: 1, accepted: false, comment: 'Write the tests first', created_at: at },
        ],
      }),
    })
    const { w } = await mountWithHandoff(RestatementPanel)
    expect(w.get('label[for=restate-text]').text()).toBe('Write a revised restatement')
    const attempt = w.get('[data-test=restatement]')
    expect(attempt.text()).toContain('1 possible misunderstanding')
    expect(attempt.get('[data-test=response]').text()).toContain('Write the tests first')
  })

  it('renders misunderstandings as inline Markdown', async () => {
    const restatements = [
      { id: 1, brief_version: 1, text: 'Plan', misunderstandings: ['Skips `app/auth.py`'], created_at: at },
    ]
    stubFetch({ 'GET /handoffs/1': detail({ role: 'sender', state: 'receiver_restated', restatements }) })
    const { w } = await mountWithHandoff(RestatementPanel)
    expect(w.get('[data-test=restatement] li code').text()).toBe('app/auth.py')
  })

  it('says "you" for the viewer and @username for the other side', async () => {
    const restatements = [{ id: 1, brief_version: 1, text: 'Plan', misunderstandings: [], created_at: at }]
    const confirmations = [{ id: 1, restatement_id: 1, accepted: false, comment: null, created_at: at }]
    const over = { state: 'sender_approved', restatements, confirmations } as const
    stubFetch({ 'GET /handoffs/1': detail({ ...over, role: 'receiver' }) })
    const asReceiver = await mountWithHandoff(RestatementPanel)
    expect(asReceiver.w.text()).toContain('Your own words for the next steps.')
    expect(asReceiver.w.get('[data-test=response]').text()).toBe('@alice requested a revision')
    asReceiver.w.unmount()
    resetState()
    stubFetch({ 'GET /handoffs/1': detail({ ...over, role: 'sender' }) })
    const asSender = await mountWithHandoff(RestatementPanel)
    expect(asSender.w.text()).toContain('@bob’s own words for the next steps.')
    expect(asSender.w.get('[data-test=response]').text()).toBe('You requested a revision')
    asSender.w.unmount()
  })
})
