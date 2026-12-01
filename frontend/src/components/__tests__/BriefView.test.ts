import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import BriefView from '@components/BriefView.vue'
import { detail } from '@tests/helpers'

describe('BriefView', () => {
  it('labels AI output and highlights unfetched links', () => {
    const w = mount(BriefView, { props: { brief: detail().brief! } })
    expect(w.text()).toContain('AI-generated')
    const gaps = w.get('[data-test=gaps]').text()
    expect(gaps).toContain('Link content could not be fetched')
    expect(gaps).toContain('no tests described')
  })

  it('shows edited-by-sender instead of AI label', () => {
    const b = detail().brief!
    const w = mount(BriefView, { props: { brief: { ...b, source: 'sender' } } })
    expect(w.text()).not.toContain('AI-generated')
    expect(w.text()).toContain('Edited by sender')
  })
})
