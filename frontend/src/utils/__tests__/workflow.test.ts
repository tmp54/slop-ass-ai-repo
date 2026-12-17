import { describe, expect, it } from 'vitest'

import type { HandoffState } from '@api/generated/handoff.schemas'
import { STAGES, currentStage } from '@utils/workflow'

describe('currentStage', () => {
  it('puts each state at the stage that is waiting to happen', () => {
    const states: Array<HandoffState> = ['submitted', 'ai_drafted', 'sender_approved', 'receiver_restated']
    expect(states.map((s) => currentStage(s))).toEqual([1, 2, 3, 5])
    expect(STAGES.map((s) => s.title)[3]).toBe('Clarify and restate')
  })

  it('marks every stage done once completed, and none without a handoff', () => {
    expect(currentStage('completed')).toBe(STAGES.length)
    expect(currentStage(null)).toBeNull()
    expect(currentStage(undefined)).toBeNull()
  })

  it('names the sender, the receiver and the AI, with the AI drafting and comparing', () => {
    expect(STAGES.map((s) => s.part)).toEqual(['sender', 'ai', 'sender', 'receiver', 'ai', 'sender'])
  })
})
