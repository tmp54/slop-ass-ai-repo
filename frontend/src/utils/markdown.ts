import DOMPurify from 'dompurify'
import MarkdownIt from 'markdown-it'

import { isHttpUrl } from './text'

// Typed HTML stays text; DOMPurify is a second layer in case markdown-it ever lets some through (D-024)
const md = new MarkdownIt({ html: false, breaks: true, linkify: true }).disable('image')
// Without a scheme, `README.md` and `main.py` would become links (.md and .py are country domains)
md.linkify.set({ fuzzyLink: false })
// Only http(s) becomes a link, the same rule as brief references
md.validateLink = isHttpUrl
md.renderer.rules.link_open = (tokens, idx, options, _env, self) => {
  tokens[idx].attrSet('target', '_blank')
  tokens[idx].attrSet('rel', 'noopener noreferrer')
  return self.renderToken(tokens, idx, options)
}
md.renderer.rules.link_close = (tokens, idx, options, _env, self) =>
  `<span class="sr-only">(opens in a new tab)</span>${self.renderToken(tokens, idx, options)}`

/** Markdown to sanitised HTML. `inline` renders a single line without the surrounding `<p>`. */
export function renderMarkdown(src: string, { inline = false } = {}): string {
  return DOMPurify.sanitize(inline ? md.renderInline(src) : md.render(src), { ADD_ATTR: ['target'] })
}
