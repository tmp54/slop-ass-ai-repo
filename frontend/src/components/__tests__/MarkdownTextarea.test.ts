import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import MarkdownTextarea from '@components/MarkdownTextarea.vue'

const preview = (w: ReturnType<typeof mount>) => w.get('[data-test=preview-tab]').trigger('mousedown', { button: 0 })

describe('MarkdownTextarea', () => {
  it('passes attributes to the textarea and previews the text as Markdown', async () => {
    const w = mount(MarkdownTextarea, { props: { modelValue: '**bold**' }, attrs: { id: 'notes', required: true } })
    expect(w.get('textarea').attributes()).toMatchObject({ id: 'notes', required: '' })
    await preview(w)
    expect(w.get('[data-test=preview] strong').text()).toBe('bold')
    expect(w.find('textarea').exists()).toBe(true) // still mounted, so labels and focus by id still find it
  })

  it('shows an empty preview and returns to Write when the text is cleared', async () => {
    const w = mount(MarkdownTextarea, { props: { modelValue: '' } })
    await preview(w)
    expect(w.get('[data-test=preview]').text()).toBe('Nothing to preview.')
    await w.setProps({ modelValue: 'sent' })
    await w.setProps({ modelValue: '' })
    await flushPromises()
    expect(w.get('textarea').isVisible()).toBe(true)
  })
})
