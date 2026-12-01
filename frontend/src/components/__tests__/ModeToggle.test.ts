import { afterEach, describe, expect, it } from 'vitest'

import ModeToggle from '@components/ModeToggle.vue'
import { mountInApp, settle } from '@tests/helpers'

afterEach(() => {
  localStorage.clear()
  document.documentElement.classList.remove('dark')
})

const item = (label: string) =>
  [...document.body.querySelectorAll<HTMLElement>('[role=menuitemradio]')].find((e) => e.textContent?.trim() === label)

describe('ModeToggle', () => {
  it('switches <html> to dark and back, and remembers the choice', async () => {
    const w = mountInApp(ModeToggle)
    for (const [label, dark, stored] of [
      ['Dark', true, 'dark'],
      ['Light', false, 'light'],
    ] as const) {
      await w.get('[data-test=mode-toggle]').trigger('keydown', { key: 'Enter' })
      await settle()
      item(label)?.click()
      await settle()
      expect(document.documentElement.classList.contains('dark')).toBe(dark)
      expect(localStorage.getItem('vueuse-color-scheme')).toBe(stored)
    }
    w.unmount()
  })
})
