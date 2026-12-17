import { mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useSessionStore } from '@stores/session'
import { callsTo, queryPlugin, resetState, settle, stubFetch } from '@tests/helpers'

import App from '../App.vue'

beforeEach(() => {
  resetState()
})

async function render(stay: boolean) {
  const f = stubFetch({ 'GET /health': { status: 'ok' }, 'POST /auth/logout': new Response(null, { status: 204 }) })
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: { template: '<i/>' } },
      { path: '/handoffs', component: { template: '<i/>' } },
      // Stands in for a form whose unsaved-changes dialog the user answers with "Stay".
      { path: '/handoffs/new', component: { template: '<i/>', beforeRouteLeave: () => !stay } },
    ],
  })
  await router.push('/handoffs/new')
  const w = mount(App, { global: { plugins: [queryPlugin, router] } })
  await w.get('[data-test=sign-out]').trigger('click')
  await settle()
  return { f, router }
}

describe('App sign-out', () => {
  it('revokes the token and goes to the sign-in page', async () => {
    const { f, router } = await render(false)
    expect(callsTo(f, 'POST /auth/logout')).toHaveLength(1)
    expect(useSessionStore().current).toBeNull()
    expect(router.currentRoute.value.path).toBe('/')
  })

  it('stays signed in when the page’s unsaved-changes guard cancels leaving', async () => {
    const { f, router } = await render(true)
    expect(callsTo(f, 'POST /auth/logout')).toHaveLength(0)
    expect(useSessionStore().current).not.toBeNull()
    expect(router.currentRoute.value.path).toBe('/handoffs/new')
  })
})
