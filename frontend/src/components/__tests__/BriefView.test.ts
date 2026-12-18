import { describe, expect, it } from 'vitest'

import AiLabel from '@components/AiLabel.vue'
import BriefView from '@components/BriefView.vue'
import { detail, mountInApp } from '@tests/helpers'

/** The AI label's tooltip text as `sender` (`you` or `@alice`) sees it. */
const hint = (sender: string) =>
  mountInApp(BriefView, { props: { sender, brief: detail().brief! } })
    .findComponent(AiLabel)
    .props('hint')

describe('BriefView', () => {
  it('tells the sender to review the AI draft, and the receiver that the sender did', () => {
    expect(hint('you')).toBe('Written by AI and may contain mistakes. You review and edit it.')
    expect(hint('@alice')).toBe(
      'Written by AI and may contain mistakes. @alice reviewed it before sharing it with you.',
    )
  })

  it('labels AI output and highlights unfetched links', () => {
    const w = mountInApp(BriefView, { props: { sender: '@alice', brief: detail().brief! } })
    expect(w.text()).toContain('AI-generated')
    const gaps = w.get('[data-test=gaps]').text()
    expect(gaps).toContain('Link content could not be fetched')
    expect(gaps).toContain('no tests described')
  })

  it('shows who edited it instead of the AI label', () => {
    const b = detail().brief!
    const w = mountInApp(BriefView, { props: { sender: '@alice', brief: { ...b, source: 'sender' } } })
    expect(w.text()).not.toContain('AI-generated')
    expect(w.text()).toContain('Edited by @alice')
  })

  it('links only http(s) references and shows anything else as text', () => {
    const b = detail().brief!
    const references = [
      { url: 'https://github.com/a/b/pull/1', title: 'PR', note: null },
      { url: 'javascript:alert(1)', title: 'Design doc', note: null },
    ]
    const w = mountInApp(BriefView, {
      // No gaps: a URL in a gap is linked too
      props: { sender: '@alice', brief: { ...b, content: { ...b.content, references, gaps: [] } } },
    })
    expect(w.findAll('a').map((a) => a.attributes('href'))).toEqual(['https://github.com/a/b/pull/1'])
    expect(w.text()).toContain('Design doc')
  })

  it('renders progress as Markdown and list items as inline Markdown', () => {
    const b = detail().brief!
    const content = { ...b.content, progress: '**Done**\n\n- one', decisions: ['Keep `retry`'] }
    const w = mountInApp(BriefView, { props: { sender: '@alice', brief: { ...b, content } } })
    expect(w.find('.typeset strong').text()).toBe('Done')
    expect(w.find('.typeset li').text()).toBe('one')
    expect(w.find('li .typeset code').text()).toBe('retry')
  })

  it('renders reference notes as inline Markdown', () => {
    const b = detail().brief!
    const references = [{ url: 'https://github.com/a/b/pull/1', title: 'PR', note: 'Changes `app/auth.py`' }]
    const w = mountInApp(BriefView, {
      props: { sender: '@alice', brief: { ...b, content: { ...b.content, references } } },
    })
    expect(w.findAll('code').map((c) => c.text())).toContain('app/auth.py')
  })

  it('says so when the AI flagged no gaps', () => {
    const b = detail().brief!
    const w = mountInApp(BriefView, {
      props: { sender: '@alice', brief: { ...b, content: { ...b.content, gaps: [] } } },
    })
    expect(w.get('[data-test=gaps]').text()).toBe('No gaps flagged by the AI.')
  })
})
