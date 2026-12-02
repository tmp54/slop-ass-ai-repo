import { beforeEach, describe, expect, it, vi } from 'vitest'
import { RouterView, createMemoryHistory, createRouter } from 'vue-router'

import { callsTo, detail, mountInApp, resetState, settle, stubFetch } from '@tests/helpers'
import NewHandoffView from '@views/NewHandoffView.vue'

const { toast } = vi.hoisted(() => ({ toast: { success: vi.fn(), warning: vi.fn() } }))
vi.mock('vue-sonner', () => ({ toast }))

beforeEach(() => {
  resetState()
  vi.clearAllMocks()
})

// Rendered through a RouterView, as in the app, so the leave guard is registered.
async function render(routes: Record<string, unknown> = {}) {
  const f = stubFetch(routes)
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

describe('NewHandoffView', () => {
  it('flags invalid fields, focuses the first one and sends nothing', async () => {
    const { w, f } = await render()
    document.body.append(w.element) // focus() needs the element in the document
    await w.get('#links').setValue('https://github.com/a/b/pull/1 not-a-url https://gitlab.com/a/b')
    await w.get('form').trigger('submit')
    expect(w.text()).toContain('Enter the username of the person taking over.')
    expect(w.text()).toContain('Give the handoff a title.')
    expect(w.text()).toContain('These aren’t GitHub links: not-a-url, https://gitlab.com/a/b')
    expect(document.activeElement?.id).toBe('receiver')
    expect(f).not.toHaveBeenCalled()
    w.unmount()
  })

  it('submits trimmed values and opens the new handoff without asking to leave', async () => {
    const { w, f, router } = await render({ 'POST /handoffs': detail({ id: 7 }) })
    await w.get('#receiver').setValue('  bob  ')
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
    await w.get('#receiver').setValue('bob')
    await w.get('#title').setValue('T')
    await w.get('#notes').setValue('n')
    await w.get('form').trigger('submit')
    await settle()
    expect(toast.warning).toHaveBeenCalledWith('Handoff created, but the AI draft failed', expect.anything())
    w.unmount()
  })
})
