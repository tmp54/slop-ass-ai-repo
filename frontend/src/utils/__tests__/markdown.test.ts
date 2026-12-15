import { describe, expect, it } from 'vitest'

import { renderMarkdown } from '@utils/markdown'

describe('renderMarkdown', () => {
  it('renders block Markdown and keeps single newlines as line breaks', () => {
    expect(renderMarkdown('# Done\n\n- **one**\n- `two`')).toContain('<li><strong>one</strong></li>')
    expect(renderMarkdown('a\nb')).toBe('<p>a<br>\nb</p>\n')
  })

  it('renders inline Markdown without a paragraph', () => {
    expect(renderMarkdown('fix **retry** in `api.py`', { inline: true })).toBe(
      'fix <strong>retry</strong> in <code>api.py</code>',
    )
  })

  it('shows typed HTML as text', () => {
    const html = renderMarkdown('<script>alert(1)</script> <img src=x onerror=alert(1)>')
    expect(html).not.toContain('<script')
    expect(html).not.toContain('<img')
    expect(html).toContain('&lt;script&gt;')
  })

  it('opens http(s) links in a new tab', () => {
    const html = renderMarkdown('[PR](https://github.com/org/repo/pull/1)')
    expect(html).toContain('href="https://github.com/org/repo/pull/1"')
    expect(html).toContain('target="_blank"')
    expect(html).toContain('rel="noopener noreferrer"')
    expect(html).toContain('<span class="sr-only">(opens in a new tab)</span>')
  })

  it('links nothing but http(s)', () => {
    for (const src of ['[x](javascript:alert(1))', '[x](mailto:a@b.io)', '[x](/relative)', 'mail a@b.io']) {
      expect(renderMarkdown(src)).not.toContain('<a')
    }
  })

  it('links bare URLs but not file names', () => {
    expect(renderMarkdown('see https://github.com/org/repo')).toContain('<a href="https://github.com/org/repo"')
    expect(renderMarkdown('see README.md and main.py')).not.toContain('<a')
  })

  it('renders no images', () => {
    expect(renderMarkdown('![pixel](https://example.com/p.png)')).not.toContain('<img')
  })
})
