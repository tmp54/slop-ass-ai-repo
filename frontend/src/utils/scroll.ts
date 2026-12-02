/** Scrolls `el` to the top of the view: smoothly, unless the user prefers reduced motion. */
export function scrollToTop(el: HTMLElement) {
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  el.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' })
}
