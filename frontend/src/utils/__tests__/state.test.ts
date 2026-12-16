import { describe, expect, it } from 'vitest'

import { detail } from '@tests/helpers'
import { actorName, nextStep } from '@utils/state'

describe('nextStep', () => {
  it('asks the sender to act on their turn and the receiver to wait', () => {
    expect(nextStep('sender', detail({ state: 'ai_drafted' }))).toMatchObject({
      tone: 'action',
      title: 'Review the AI draft',
    })
    expect(nextStep('receiver', detail({ state: 'ai_drafted' }))?.tone).toBe('waiting')
  })

  it('turns waiting into an action when the sender has unanswered questions', () => {
    expect(nextStep('sender', detail({ state: 'sender_approved' }))).toMatchObject({
      tone: 'waiting',
      title: 'Waiting for @bob to restate',
    })
    expect(nextStep('sender', detail({ state: 'sender_approved', unanswered_count: 1 }))).toMatchObject({
      tone: 'action',
      title: 'Answer @bob’s question',
    })
    expect(nextStep('sender', detail({ state: 'sender_approved', unanswered_count: 3 }))?.title).toBe(
      'Answer 3 questions',
    )
  })

  it('quotes the revision comment to the receiver', () => {
    const d = detail({
      state: 'sender_approved',
      last_event: 'request_revision',
      last_actor: 'sender',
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
