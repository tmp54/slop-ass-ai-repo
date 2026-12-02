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

  it('shows the generic error and stays signed out without pointing at either field', async () => {
    const { w } = await render({
      'POST /auth/login': apiError(401, 'invalid_credentials', 'Wrong username or password'),
    })
    document.body.append(w.element) // focus() needs the element in the document
    await fill(w)
    expect(w.get('[data-test=error]').text()).toContain('Wrong username or password')
    expect(useSessionStore().current).toBeNull()
    expect(w.find('[aria-invalid=true]').exists()).toBe(false)
    expect(document.activeElement?.id).not.toBe('password')
    w.unmount()
  })

  it('signs in with anything filled in, leaving the account rules to registering', async () => {
    const { w, f } = await render({
      'POST /auth/login': apiError(401, 'invalid_credentials', 'Wrong username or password'),
    })
    document.body.append(w.element)
    await w.get('form').trigger('submit')
    expect(w.get('#username-e').text()).toBe('Enter a username.')
    expect(w.get('#password-e').text()).toBe('Enter a password.')
    expect(document.activeElement?.id).toBe('username')
    expect(f).not.toHaveBeenCalled()
    await w.get('#username').setValue('a b')
    await w.get('#password').setValue('short')
    await w.get('form').trigger('submit')
    await settle()
    expect(callsTo(f, 'POST /auth/login')).toHaveLength(1)
    expect(w.find('[data-slot=field-error]').exists()).toBe(false)
    w.unmount()
  })

  it('checks the account rules before registering and focuses the first problem', async () => {
    const { w, f } = await render({})
    document.body.append(w.element)
    await w.get('[data-test=switch-mode]').trigger('click')
    await w.get('#username').setValue('a b')
    await w.get('#password').setValue('short')
    await w.get('form').trigger('submit')
    expect(w.get('#username-e').text()).toBe('Use 3–32 letters, digits, “_” or “-”.')
    expect(w.get('#password-e').text()).toBe('Use at least 8 characters.')
    expect(document.activeElement?.id).toBe('username')
    expect(f).not.toHaveBeenCalled()
    w.unmount()
  })

  it('keeps a refused registration generic, but puts the server’s rule messages on their field', async () => {
    const refused = 'Could not create the account. Try another username, or sign in if you already have one.'
    const routes: Record<string, unknown> = { 'POST /auth/register': apiError(400, 'registration_failed', refused) }
    const { w } = await render(routes)
    document.body.append(w.element)
    await w.get('[data-test=switch-mode]').trigger('click')
    await fill(w)
    expect(w.get('[data-test=error]').text()).toContain(refused)
    expect(w.find('#username-e').exists()).toBe(false)

    const details = [{ loc: ['body', 'password'], msg: 'Use at most 128 characters.' }]
    routes['POST /auth/register'] = apiError(422, 'validation_error', 'Request validation failed', details)
    await w.get('form').trigger('submit')
    await settle()
    expect(w.get('#password-e').text()).toBe('Use at most 128 characters.')
    expect(w.find('[data-test=error]').exists()).toBe(false)
    expect(document.activeElement?.id).toBe('password')
    w.unmount()
  })

  it('shows and hides the password', async () => {
    const { w } = await render({})
    const toggle = w.get('[data-test=toggle-password]')
    expect(w.get('#password').attributes('type')).toBe('password')
    await toggle.trigger('click')
    expect(w.get('#password').attributes('type')).toBe('text')
    expect(toggle.attributes('aria-label')).toBe('Hide password')
  })

  it('registers through the same form', async () => {
    const { w, f } = await render({ 'POST /auth/register': { username: 'alice', token: 'tok' } })
    await w.get('[data-test=switch-mode]').trigger('click')
    await fill(w)
    expect(callsTo(f, 'POST /auth/register')).toHaveLength(1)
    expect(useSessionStore().current?.username).toBe('alice')
  })
})
