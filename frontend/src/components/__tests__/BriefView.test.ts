import { describe, expect, it } from 'vitest'

import BriefView from '@components/BriefView.vue'
import { detail, mountInApp } from '@tests/helpers'

describe('BriefView', () => {
  it('labels AI output and highlights unfetched links', () => {
    const w = mountInApp(BriefView, { props: { brief: detail().brief! } })
    expect(w.text()).toContain('AI-generated')
    const gaps = w.get('[data-test=gaps]').text()
    expect(gaps).toContain('Link content could not be fetched')
    expect(gaps).toContain('no tests described')
  })

  it('shows edited-by-sender instead of AI label', () => {
    const b = detail().brief!
    const w = mountInApp(BriefView, { props: { brief: { ...b, source: 'sender' } } })
    expect(w.text()).not.toContain('AI-generated')
    expect(w.text()).toContain('Edited by sender')
  })

  it('links only http(s) references and shows anything else as text', () => {
    const b = detail().brief!
    const references = [
      { url: 'https://github.com/a/b/pull/1', title: 'PR', note: null },
      { url: 'javascript:alert(1)', title: 'Design doc', note: null },
    ]
    const w = mountInApp(BriefView, { props: { brief: { ...b, content: { ...b.content, references } } } })
    expect(w.findAll('a').map((a) => a.attributes('href'))).toEqual(['https://github.com/a/b/pull/1'])
    expect(w.text()).toContain('Design doc')
  })

  it('says so when the AI flagged no gaps', () => {
    const b = detail().brief!
    const w = mountInApp(BriefView, { props: { brief: { ...b, content: { ...b.content, gaps: [] } } } })
    expect(w.get('[data-test=gaps]').text()).toBe('No gaps flagged by the AI.')
  })
})
