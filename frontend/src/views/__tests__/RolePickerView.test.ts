import { mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useSessionStore } from '@stores/session'
import { resetState } from '@tests/helpers'
import RolePickerView from '@views/RolePickerView.vue'

beforeEach(() => {
  resetState()
})

describe('RolePickerView', () => {
  it('stores the chosen role', async () => {
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/', component: RolePickerView },
        { path: '/handoffs', component: { template: '<i/>' } },
      ],
    })
    const w = mount(RolePickerView, { global: { plugins: [router] } })
    expect(w.get('[data-test=continue]').attributes('disabled')).toBeDefined()
    await w.get('[data-test=pick-receiver]').trigger('click')
    expect(useSessionStore().role).toBeNull()
    await w.get('form').trigger('submit')
    expect(useSessionStore().role).toBe('receiver')
  })
})
