import { mount } from '@vue/test-utils'
import { expect, it } from 'vitest'

import type { HandoffState } from '@api/generated/handoff.schemas'
import StatusStepper from '@components/StatusStepper.vue'

it('tracks the next milestone on both layouts through revision and completion', async () => {
  const wrapper = mount(StatusStepper, { props: { state: 'submitted' } })
  const transitions: Array<[HandoffState, number, string]> = [
    ['submitted', 1, 'AI drafting'],
    ['ai_drafted', 2, 'Sender approval'],
    ['sender_approved', 3, 'Receiver restatement'],
    ['receiver_restated', 4, 'Sender confirmation'],
    ['sender_approved', 3, 'Receiver restatement'],
    ['receiver_restated', 4, 'Sender confirmation'],
  ]
  for (const [state, done, action] of transitions) {
    await wrapper.setProps({ state })
    expect(wrapper.findAll('li svg')).toHaveLength(done)
    expect(wrapper.get('li[aria-current="step"]').text()).toContain(action)
    const mobileLabel = wrapper.get('p[aria-current="step"]').text().replaceAll(/\s+/g, ' ')
    expect(mobileLabel).toBe(`Step ${done + 1} of 5: ${action}`)
  }
  await wrapper.setProps({ state: 'completed' })
  expect(wrapper.findAll('li svg')).toHaveLength(5)
  expect(wrapper.find('[aria-current]').exists()).toBe(false)
})
