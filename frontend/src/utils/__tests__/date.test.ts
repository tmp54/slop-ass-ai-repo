import { describe, expect, it } from 'vitest'

import { formatDateTime, formatRelative } from '@utils/date'

describe('formatDateTime', () => {
  it('formats in local time as YYYY-MM-DD HH:mm:ss with zero padding', () => {
    // Built from local fields, so the expectation holds in any timezone.
    expect(formatDateTime(new Date(2026, 0, 2, 3, 4, 5).toISOString())).toBe('2026-01-02 03:04:05')
  })
})

describe('formatRelative', () => {
  const now = new Date(2026, 5, 15, 12, 0, 0).getTime()
  const ago = (s: number) => new Date(now - s * 1000).toISOString()

  it('rounds to the largest whole unit and switches to a date after a week', () => {
    expect(formatRelative(ago(10), now)).toBe('just now')
    expect(formatRelative(ago(5 * 60), now)).toBe('5 minutes ago')
    expect(formatRelative(ago(3 * 3600), now)).toBe('3 hours ago')
    expect(formatRelative(ago(86_400), now)).toBe('yesterday')
    expect(formatRelative(ago(8 * 86_400), now)).toBe(`on ${formatDateTime(ago(8 * 86_400)).slice(0, 10)}`)
  })
})
