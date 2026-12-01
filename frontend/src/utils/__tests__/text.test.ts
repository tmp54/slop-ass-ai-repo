import { describe, expect, it } from 'vitest'

import { isGitHubUrl } from '@utils/text'

describe('isGitHubUrl', () => {
  it('accepts http(s) links on github.com', () => {
    expect(isGitHubUrl('https://github.com/a/b/pull/1')).toBe(true)
    expect(isGitHubUrl('http://www.GitHub.com/a/b/issues/2')).toBe(true)
  })

  it('rejects other hosts, lookalikes and other schemes', () => {
    expect(isGitHubUrl('https://gitlab.com/a/b')).toBe(false)
    expect(isGitHubUrl('https://github.com.evil.io/a/b')).toBe(false)
    expect(isGitHubUrl('javascript://github.com/%0Aalert(1)')).toBe(false)
    expect(isGitHubUrl('github.com/a/b')).toBe(false)
  })
})
