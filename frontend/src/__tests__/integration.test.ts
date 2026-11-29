// Opt-in: VITE_TEST_BACKEND_URL=http://localhost:8000 pnpm test
import { createPinia, setActivePinia } from 'pinia'
import { describe, expect, it, vi } from 'vitest'

import { approve, askQuestion, complete, confirm, createHandoff, getHandoff, restate } from '../api/generated/handoff'
import { useSessionStore } from '../stores/session'

const url = import.meta.env.VITE_TEST_BACKEND_URL
describe.skipIf(!url)('live backend happy path', () => {
  it('runs the whole workflow', async () => {
    setActivePinia(createPinia())
    vi.stubEnv('VITE_API_BASE_URL', url)
    const session = useSessionStore()
    session.setRole('sender')
    const h = await createHandoff({ title: 'it', notes: 'notes', links: ['https://github.com/a/b/pull/1'] })
    expect(h.state).toBe('ai_drafted')
    expect((await approve(h.id)).state).toBe('sender_approved')
    session.setRole('receiver')
    expect((await getHandoff(h.id)).brief).not.toBeNull()
    expect((await restate(h.id, { text: 'I will do X' })).state).toBe('receiver_restated')
    await askQuestion(h.id, { text: 'q?' }).catch(() => undefined)
    session.setRole('sender')
    expect((await confirm(h.id, null)).state).toBe('sender_confirmed')
    expect((await complete(h.id)).state).toBe('completed')
    await expect(approve(h.id)).rejects.toMatchObject({ status: 409, code: 'invalid_transition' })
  })
})
