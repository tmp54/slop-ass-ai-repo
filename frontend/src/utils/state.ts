import type { Actor, HandoffDetail, HandoffEvent, HandoffState, HandoffSummary } from '@api/generated/handoff.schemas'

import { handle } from './text'

export const STATE_ORDER: Array<HandoffState> = [
  'submitted',
  'ai_drafted',
  'sender_approved',
  'receiver_restated',
  'completed',
]

export const STATE_LABEL: Record<HandoffState, string> = {
  submitted: 'Submitted',
  ai_drafted: 'AI drafted',
  sender_approved: 'Sender approved',
  receiver_restated: 'Receiver restated',
  completed: 'Completed',
}

/** Who has to act next in each state; null once the handoff is complete. */
export const TURN: Record<HandoffState, Actor | null> = {
  submitted: 'sender',
  ai_drafted: 'sender',
  sender_approved: 'receiver',
  receiver_restated: 'sender',
  completed: null,
}

/** Names a participant in messages: `you` for the viewer, `@username` for the other side, `AI` for the pipeline. */
export function actorName(actor: Actor, d: Pick<HandoffSummary, 'sender' | 'receiver' | 'role'>): string {
  if (actor === 'ai') {
    return 'AI'
  }
  return actor === d.role ? 'you' : handle(actor === 'sender' ? d.sender : d.receiver)
}

/** Completes "<actor> …" in the history and in live-update toasts. */
export const EVENT_LABEL: Record<HandoffEvent, string> = {
  submit: 'submitted the handoff',
  draft: 'drafted the brief',
  approve: 'approved the brief',
  restate: 'restated the next steps',
  request_revision: 'requested a revision',
  confirm: 'confirmed the restatement and completed the handoff',
}

export interface NextStep {
  tone: 'action' | 'waiting'
  title: string
  description: string
  /** The sender's revision comment, shown to the receiver as a quote. */
  quote?: string
}

/** What the viewer should do now, or what they are waiting for; null once the handoff is complete. */
export function nextStep(role: Actor, d: HandoffDetail): NextStep | null {
  if (d.state === 'completed') {
    return null
  }
  const sender = handle(d.sender)
  const receiver = handle(d.receiver)
  if (role === 'sender') {
    const unanswered = d.questions.filter((q) => q.answer === null).length
    switch (d.state) {
      case 'submitted':
        return {
          tone: 'action',
          title: 'Draft the brief with AI',
          description: 'The AI draft has not been produced yet, or it failed. Your notes are saved, so you can retry.',
        }
      case 'ai_drafted':
        return {
          tone: 'action',
          title: 'Review the AI draft',
          description: `Check the brief and fix anything that is wrong. Once you approve it, ${receiver} can read it and it can no longer be edited.`,
        }
      case 'sender_approved':
        return unanswered
          ? {
              tone: 'action',
              title: unanswered === 1 ? `Answer ${receiver}’s question` : `Answer ${unanswered} questions`,
              description: `${receiver} is waiting on your answer before restating the next steps.`,
            }
          : {
              tone: 'waiting',
              title: `Waiting for ${receiver}`,
              description: `${receiver} is reading the brief and will restate the next steps. This page updates live.`,
            }
      default:
        return {
          tone: 'action',
          title: `Review ${receiver}’s restatement`,
          description:
            'Compare it with your brief side by side. Confirming completes the handoff; if something is off, ask for a revision.',
        }
    }
  }
  switch (d.state) {
    case 'submitted':
    case 'ai_drafted':
      return {
        tone: 'waiting',
        title: `Waiting for ${sender} to approve the brief`,
        description: `You can read it as soon as ${sender} approves it. This page updates live.`,
      }
    case 'sender_approved': {
      const last = d.confirmations.at(-1)
      return last && !last.accepted
        ? {
            tone: 'action',
            title: 'Revise your restatement',
            description: `${sender} asked for a revision:`,
            quote: last.comment ?? undefined,
          }
        : {
            tone: 'action',
            title: 'Read the brief, then restate the next steps',
            description: `Write what you will do next in your own words. Ask ${sender} if anything is unclear.`,
          }
    }
    default:
      return {
        tone: 'waiting',
        title: `Waiting for ${sender} to review your restatement`,
        description: `${sender} will confirm it or ask for a revision. This page updates live.`,
      }
  }
}
