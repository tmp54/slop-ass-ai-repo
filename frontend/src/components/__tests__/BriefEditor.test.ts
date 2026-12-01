import { describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { RouterView, createMemoryHistory, createRouter } from 'vue-router'

import BriefEditor from '@components/BriefEditor.vue'
import { detail, mountInApp, settle } from '@tests/helpers'

// Rendered through a RouterView, as in the app, so its leave guard is registered.
async function render() {
  const onSave = vi.fn()
  const b = detail().brief!
  // A brief saved before references had to be GitHub links (D-018)
  const content = { ...b.content, references: [{ url: 'https://example.com/doc', title: 'Doc', note: null }] }
  const props = { content, version: 1, source: 'ai' as const, busy: false, onSave }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/', component: defineComponent(() => () => h(BriefEditor, props)) }],
  })
  await router.push('/')
  const w = mountInApp(RouterView, { plugins: [router] })
  await settle()
  return { w, onSave }
}

describe('BriefEditor', () => {
  it('flags references outside github.com and saves once they are fixed', async () => {
    const { w, onSave } = await render()
    await w.get('form').trigger('submit')
    expect(w.text()).toContain('Use a github.com link.')
    expect(onSave).not.toHaveBeenCalled()

    await w.get('#ref-0-url').setValue('https://github.com/a/b/pull/2')
    expect(w.text()).not.toContain('Use a github.com link.')
    await w.get('form').trigger('submit')
    expect(onSave.mock.calls[0][0].references).toEqual([
      { url: 'https://github.com/a/b/pull/2', title: 'Doc', note: null },
    ])
    w.unmount()
  })
})
