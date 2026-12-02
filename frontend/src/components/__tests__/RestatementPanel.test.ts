import { beforeEach, describe, expect, it } from 'vitest'

import RestatementPanel from '@components/RestatementPanel.vue'
import { useSessionStore } from '@stores/session'
import { detail, mountWithHandoff, resetState, stubFetch } from '@tests/helpers'

const at = '2026-01-01T00:00:00Z'

beforeEach(() => {
  resetState()
  useSessionStore().setRole('receiver')
})

describe('RestatementPanel', () => {
  it('shows attempts newest first with the sender’s revision comment', async () => {
    stubFetch({
      'GET /handoffs/1': detail({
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
})
