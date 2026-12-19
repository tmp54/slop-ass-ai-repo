import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { getGetHandoffQueryKey } from '@api/generated/handoff'
import type { HandoffState } from '@api/generated/handoff.schemas'
import { queryClient } from '@api/query'
import WorkflowGuide from '@components/WorkflowGuide.vue'
import { detail, mountInApp, resetState, settle, stubFetch } from '@tests/helpers'

beforeEach(() => {
  resetState()
})
afterEach(() => {
  document.body.innerHTML = ''
})

async function openGuide(path: string, state?: HandoffState) {
  const f = stubFetch({})
  if (state) {
    queryClient.setQueryData(getGetHandoffQueryKey(1), detail({ state }))
  }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: String.raw`/handoffs/:id(\d+)`, component: { template: '<i/>' } },
      { path: '/:p(.*)*', component: { template: '<i/>' } },
    ],
  })
  await router.push(path)
  const w = mountInApp(WorkflowGuide, { plugins: [router] })
  await w.get('[data-test=workflow-guide]').trigger('click')
  await settle()
  const stages = [...document.body.querySelectorAll('[data-test=stage]')]
  return { w, f, stages, body: document.body }
}

describe('WorkflowGuide', () => {
  it('shows the whole lifecycle with who does each stage, and explains the revision loop', async () => {
    const { w, stages, body } = await openGuide('/handoffs')
    expect(stages.map((s) => s.querySelector('span.font-medium')?.textContent)).toEqual([
      'Submit the handoff',
      'Draft the brief',
      'Review and approve',
      'Clarify and restate',
      'Compare understanding',
      'Confirm or request a revision',
    ])
    expect(stages.map((s) => s.querySelector('[data-part]')?.textContent?.trim())).toEqual([
      'Sender',
      'AI',
      'Sender',
      'Receiver',
      'AI',
      'Sender',
    ])
    expect(body.querySelector('[data-test=revision-loop]')?.textContent).toContain('goes back to stage 4')
    w.unmount()
  })

  it('marks no stage when it is opened outside a handoff, and sends nothing', async () => {
    const { w, f, stages, body } = await openGuide('/handoffs')
    expect(body.querySelector('[data-test=here]')).toBeNull()
    expect(stages.some((s) => s.hasAttribute('aria-current'))).toBe(false)
    expect(f).not.toHaveBeenCalled()
    w.unmount()
  })

  it('marks where the open handoff is, and which stages are done', async () => {
    const { w, f, stages, body } = await openGuide('/handoffs/1', 'sender_approved')
    expect(stages.map((s) => s.getAttribute('aria-current'))).toEqual([null, null, null, 'step', null, null])
    expect(body.querySelectorAll('[data-test=here]')).toHaveLength(1)
    expect(stages[3].textContent).toContain('You are here')
    expect(stages.slice(0, 3).every((s) => s.textContent?.includes('(done)'))).toBe(true)
    expect(f).not.toHaveBeenCalled()
    w.unmount()
  })

  it('marks every stage done for a completed handoff, with none current', async () => {
    const { w, stages, body } = await openGuide('/handoffs/1', 'completed')
    expect(body.querySelector('[data-test=here]')).toBeNull()
    expect(stages.every((s) => s.textContent?.includes('(done)'))).toBe(true)
    w.unmount()
  })

  it('closes with Escape and leaves the page as it was', async () => {
    const { w, body } = await openGuide('/handoffs')
    expect(body.querySelector('[data-test=workflow-guide-content]')).not.toBeNull()
    body
      .querySelector('[data-test=workflow-guide-content]')
      ?.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    await settle()
    expect(body.querySelector('[data-test=workflow-guide-content]')).toBeNull()
    expect(w.find('[data-test=workflow-guide]').exists()).toBe(true)
    w.unmount()
  })
})
