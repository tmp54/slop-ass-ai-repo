import { describe, expect, it } from 'vitest'

import { router } from '../router'

const scroll = router.options.scrollBehavior!
// scrollBehavior ignores the locations, so any will do.
const at = () => router.currentRoute.value

describe('router scrollBehavior', () => {
  it('starts a new page at the top, e.g. a handoff opened after creating it', () => {
    expect(scroll(at(), at(), null)).toEqual({ top: 0 })
  })

  it('restores the position on back and forward', () => {
    expect(scroll(at(), at(), { left: 0, top: 640 })).toEqual({ left: 0, top: 640 })
  })
})
