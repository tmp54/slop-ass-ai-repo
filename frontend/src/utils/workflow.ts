import type { HandoffState } from '@api/generated/handoff.schemas'

export type Part = 'sender' | 'receiver' | 'ai'

export interface Stage {
  title: string
  part: Part
  description: string
}

/** The handoff from start to finish, as the Workflow Guide tells it. */
export const STAGES: Array<Stage> = [
  {
    title: 'Submit the handoff',
    part: 'sender',
    description: 'Write down where the work stands and add the GitHub pull requests or issues it relates to.',
  },
  {
    title: 'Draft the brief',
    part: 'ai',
    description:
      'The AI turns the notes and links into a structured brief and lists gaps: facts the receiver needs that the inputs do not give. It can make mistakes.',
  },
  {
    title: 'Review and approve',
    part: 'sender',
    description:
      'Check the brief, fix anything wrong and answer the gaps. Nothing reaches the receiver until the sender approves it, and after that the brief cannot be edited.',
  },
  {
    title: 'Clarify and restate',
    part: 'receiver',
    description: 'Read the brief, ask the sender questions, then write the next steps in their own words.',
  },
  {
    title: 'Compare understanding',
    part: 'ai',
    description:
      'The AI compares the restatement with the approved brief and lists possible misunderstandings. It only points them out; it does not decide anything.',
  },
  {
    title: 'Confirm or request a revision',
    part: 'sender',
    description: 'Confirm that the receiver understood, which completes the handoff, or ask for another restatement.',
  },
]

export const PART_LABEL: Record<Part, string> = { sender: 'Sender', receiver: 'Receiver', ai: 'AI' }

/**
 * The stage a handoff is at, as an index into STAGES. The AI compares a restatement as soon as it arrives, so no
 * handoff ever waits at "Compare understanding": a restated handoff waits for the sender's confirmation. STAGES.length
 * means every stage is done.
 */
const STAGE_OF_STATE: Record<HandoffState, number> = {
  submitted: 1,
  ai_drafted: 2,
  sender_approved: 3,
  receiver_restated: 5,
  completed: STAGES.length,
}

export function currentStage(state: HandoffState | null | undefined): number | null {
  return state ? STAGE_OF_STATE[state] : null
}
