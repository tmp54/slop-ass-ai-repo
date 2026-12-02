import { beforeEach, describe, expect, it, vi } from 'vitest'
import { RouterView, createMemoryHistory, createRouter } from 'vue-router'

import { apiError, callsTo, detail, mountInApp, resetState, settle, stubFetch } from '@tests/helpers'
import NewHandoffView from '@views/NewHandoffView.vue'

const PEOPLE = { 'GET /users': [{ username: 'bob' }, { username: 'carol' }] }

const { toast } = vi.hoisted(() => ({ toast: { success: vi.fn(), warning: vi.fn() } }))
vi.mock('vue-sonner', () => ({ toast }))

beforeEach(() => {
  resetState()
  vi.clearAllMocks()
  HTMLElement.prototype.scrollIntoView = vi.fn() // jsdom has no layout; the combobox scrolls its highlighted option
})

// Rendered through a RouterView, as in the app, so the leave guard is registered.
async function render(routes: Record<string, unknown> = {}) {
  const f = stubFetch({ ...PEOPLE, ...routes })
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/handoffs/new', component: NewHandoffView },
      { path: '/:p(.*)*', component: { template: '<i/>' } },
    ],
  })
  await router.push('/handoffs/new')
  const w = mountInApp(RouterView, { plugins: [router] })
  await settle()
  return { w, f, router }
}

const dialogButton = (text: string) =>
  [...document.body.querySelectorAll<HTMLElement>('[role=alertdialog] button')].find(
    (b) => b.textContent?.trim() === text,
  )

const options = () => [...document.body.querySelectorAll<HTMLElement>('[role=option]')]

/** Types the start of a username into the receiver combobox and picks the matching person. */
async function pickReceiver(w: Awaited<ReturnType<typeof render>>['w'], name: string) {
  await w.get('#receiver').setValue(name.slice(0, 2))
  await settle()
  options()
    .find((o) => o.textContent?.trim() === `@${name}`)
    ?.click()
  await settle()
}

describe('NewHandoffView', () => {
  it('flags invalid fields, focuses the first one and sends nothing', async () => {
    const { w, f } = await render()
    document.body.append(w.element) // focus() needs the element in the document
    await w.get('#links').setValue('https://github.com/a/b/pull/1 not-a-url https://gitlab.com/a/b')
    await w.get('form').trigger('submit')
    expect(w.text()).toContain('Choose the person taking over.')
    expect(w.text()).toContain('Give the handoff a title.')
    expect(w.text()).toContain('These aren’t GitHub links: not-a-url, https://gitlab.com/a/b')
    expect(document.activeElement?.id).toBe('receiver')
    expect(callsTo(f, 'POST /handoffs')).toHaveLength(0)
    w.unmount()
  })

  it('offers the people whose username matches what was typed', async () => {
    const { w } = await render()
    await w.get('#receiver').setValue('ca')
    await settle()
    expect(options().map((o) => o.textContent?.trim())).toEqual(['@carol'])
    w.unmount()
  })

  it('shows on the receiver field when their account is gone by the time of submit', async () => {
    const { w } = await render({ 'POST /handoffs': apiError(422, 'unknown_receiver', 'No account named @bob') })
    document.body.append(w.element)
    await pickReceiver(w, 'bob')
    await w.get('#title').setValue('T')
    await w.get('#notes').setValue('n')
    await w.get('form').trigger('submit')
    await settle()
    expect(w.get('#receiver-e').text()).toBe('No account named @bob')
    expect(w.find('[data-test=error]').exists()).toBe(false) // not repeated in the form's alert
    expect(document.activeElement?.id).toBe('receiver')
    w.unmount()
  })

  it('submits trimmed values and opens the new handoff without asking to leave', async () => {
    const { w, f, router } = await render({ 'POST /handoffs': detail({ id: 7 }) })
    await pickReceiver(w, 'bob')
    await w.get('#title').setValue('  Payments  ')
    await w.get('#notes').setValue('Retries done')
    await w.get('form').trigger('submit')
    await settle()
    expect(callsTo(f, 'POST /handoffs')[0][1]?.body).toBe(
      JSON.stringify({ receiver: 'bob', title: 'Payments', notes: 'Retries done', links: [] }),
    )
    expect(router.currentRoute.value.path).toBe('/handoffs/7')
    expect(toast.success).toHaveBeenCalled()
    w.unmount()
  })

  it('asks before leaving with unsaved changes', async () => {
    const { w, router } = await render()
    void router.push('/handoffs')
    await settle()
    expect(router.currentRoute.value.path).toBe('/handoffs') // nothing typed, nothing to lose

    await router.push('/handoffs/new')
    await settle()
    await w.get('#notes').setValue('Half-written note')
    void router.push('/handoffs')
    await settle()
    dialogButton('Keep editing')?.click()
    await settle()
    expect(router.currentRoute.value.path).toBe('/handoffs/new')
    expect(w.get<HTMLTextAreaElement>('#notes').element.value).toBe('Half-written note')

    void router.push('/handoffs')
    await settle()
    dialogButton('Leave and discard')?.click()
    await settle()
    expect(router.currentRoute.value.path).toBe('/handoffs')
    w.unmount()
  })

  it('warns when the handoff was created without an AI draft', async () => {
    const { w } = await render({ 'POST /handoffs': detail({ id: 7, state: 'submitted', brief: null }) })
    await pickReceiver(w, 'bob')
    await w.get('#title').setValue('T')
    await w.get('#notes').setValue('n')
    await w.get('form').trigger('submit')
    await settle()
    expect(toast.warning).toHaveBeenCalledWith('Handoff created, but the AI draft failed', expect.anything())
    w.unmount()
  })
})
