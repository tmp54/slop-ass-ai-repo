import { beforeEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useSessionStore } from '@stores/session'
import { apiError, callsTo, mountInApp, resetState, settle, stubFetch } from '@tests/helpers'
import LoginView from '@views/LoginView.vue'

beforeEach(() => {
  resetState()
  useSessionStore().signOut()
})

async function render(routes: Record<string, unknown>) {
  const f = stubFetch(routes)
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:p(.*)*', component: { template: '<i/>' } }],
  })
  const w = mountInApp(LoginView, { plugins: [router] })
  await settle()
  return { w, f, router }
}

async function fill(w: Awaited<ReturnType<typeof render>>['w']) {
  await w.get('#username').setValue('alice')
  await w.get('#password').setValue('correct horse')
  await w.get('form').trigger('submit')
  await settle()
}

describe('LoginView', () => {
  it('signs in, stores the session and goes to the list', async () => {
    const { w, f, router } = await render({ 'POST /auth/login': { username: 'alice', token: 'tok' } })
    await fill(w)
    expect(callsTo(f, 'POST /auth/login')[0][1]?.body).toBe(
      JSON.stringify({ username: 'alice', password: 'correct horse' }),
    )
    expect(useSessionStore().current).toEqual({ username: 'alice', token: 'tok' })
    expect(router.currentRoute.value.path).toBe('/handoffs')
  })

  it('shows the error and stays signed out when the credentials are wrong', async () => {
    const { w } = await render({
      'POST /auth/login': apiError(401, 'invalid_credentials', 'Wrong username or password'),
    })
    await fill(w)
    expect(w.get('[data-test=error]').text()).toContain('Wrong username or password')
    expect(useSessionStore().current).toBeNull()
  })

  it('registers through the same form', async () => {
    const { w, f } = await render({ 'POST /auth/register': { username: 'alice', token: 'tok' } })
    await w.get('[data-test=switch-mode]').trigger('click')
    await fill(w)
    expect(callsTo(f, 'POST /auth/register')).toHaveLength(1)
    expect(useSessionStore().current?.username).toBe('alice')
  })
})
