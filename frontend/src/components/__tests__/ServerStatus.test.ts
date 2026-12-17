import { beforeEach, describe, expect, it } from 'vitest'

import ServerStatus from '@components/ServerStatus.vue'
import { callsTo, mountInApp, resetState, settle, stubFetch } from '@tests/helpers'

beforeEach(() => {
  resetState()
})

describe('ServerStatus', () => {
  it('shows a quiet "connected" mark while the backend answers', async () => {
    const f = stubFetch({ 'GET /health': { status: 'ok' } })
    const w = mountInApp(ServerStatus)
    await settle()
    expect(callsTo(f, 'GET /health')).toHaveLength(1)
    expect(w.get('[data-test=server-up]').text()).toBe('Server connected')
    expect(w.find('[data-test=server-down]').exists()).toBe(false)
    w.unmount()
  })

  it('says so when the backend cannot be reached, and recovers on retry', async () => {
    const routes: Record<string, unknown> = {}
    stubFetch(routes).mockRejectedValueOnce(new TypeError('Failed to fetch')) // fetch itself rejects when offline
    const w = mountInApp(ServerStatus)
    await settle()
    expect(w.get('[data-test=server-down]').text()).toContain('Can’t reach the server')
    expect(w.find('[data-test=server-up]').exists()).toBe(false)
    routes['GET /health'] = { status: 'ok' }
    await w.get('[data-test=server-down]').trigger('click')
    await settle()
    expect(w.find('[data-test=server-down]').exists()).toBe(false)
    expect(w.find('[data-test=server-up]').exists()).toBe(true)
    w.unmount()
  })

  it('treats an error answer as down too', async () => {
    stubFetch({})
    const w = mountInApp(ServerStatus)
    await settle()
    expect(w.find('[data-test=server-down]').exists()).toBe(true)
    w.unmount()
  })
})
