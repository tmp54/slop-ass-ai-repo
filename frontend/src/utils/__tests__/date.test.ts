import { describe, expect, it } from 'vitest'

import { formatDateTime } from '@utils/date'

describe('formatDateTime', () => {
  it('formats in local time as YYYY-MM-DD HH:mm:ss with zero padding', () => {
    // Built from local fields, so the expectation holds in any timezone.
    expect(formatDateTime(new Date(2026, 0, 2, 3, 4, 5).toISOString())).toBe('2026-01-02 03:04:05')
  })
})
