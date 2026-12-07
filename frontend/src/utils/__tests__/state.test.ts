import { describe, expect, it } from 'vitest'

import { detail } from '@tests/helpers'
import { actorName, nextStep } from '@utils/state'

const question = { id: 1, text: 'q', answer: null, created_at: '2026-01-01T00:00:00Z', answered_at: null }

describe('nextStep', () => {
  it('asks the sender to act on their turn and the receiver to wait', () => {
    expect(nextStep('sender', detail({ state: 'ai_drafted' }))).toMatchObject({
      tone: 'action',
      title: 'Review the AI draft',
    })
    expect(nextStep('receiver', detail({ state: 'ai_drafted' }))?.tone).toBe('waiting')
  })

  it('turns waiting into an action when the sender has unanswered questions', () => {
    expect(nextStep('sender', detail({ state: 'sender_approved' }))?.tone).toBe('waiting')
    expect(nextStep('sender', detail({ state: 'sender_approved', questions: [question] }))).toMatchObject({
      tone: 'action',
      title: 'Answer @bob’s question',
    })
  })

  it('quotes the revision comment to the receiver', () => {
    const d = detail({
      state: 'sender_approved',
      confirmations: [
        { id: 1, restatement_id: 1, accepted: false, comment: 'Tests first', created_at: '2026-01-01T00:00:00Z' },
      ],
    })
    expect(nextStep('receiver', d)).toMatchObject({ title: 'Revise your restatement', quote: 'Tests first' })
  })

  it('has nothing left to do once completed', () => {
    const d = detail({ state: 'completed' })
    expect(nextStep('sender', d)).toBeNull()
    expect(nextStep('receiver', d)).toBeNull()
  })
})

describe('actorName', () => {
  it('says "you" for the viewer, @username for the other side and AI for the pipeline', () => {
    const asSender = detail({ role: 'sender' })
    expect((['sender', 'receiver', 'ai'] as const).map((a) => actorName(a, asSender))).toEqual(['you', '@bob', 'AI'])
    const asReceiver = detail({ role: 'receiver' })
    expect(actorName('sender', asReceiver)).toBe('@alice')
    expect(actorName('receiver', asReceiver)).toBe('you')
  })
})
