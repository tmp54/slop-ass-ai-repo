import { VueQueryPlugin } from '@tanstack/vue-query'
import type { VueQueryPluginOptions } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { vi } from 'vitest'
import type { Component, Plugin } from 'vue'
import { defineComponent, h, provide, ref } from 'vue'

import type { HandoffDetail } from '@api/generated/handoff.schemas'
import { queryClient } from '@api/query'
import { TooltipProvider } from '@components/ui/tooltip'
import type { Handoff } from '@composables/useHandoff'
import { HANDOFF, useHandoff } from '@composables/useHandoff'
import { useSessionStore } from '@stores/session'

export function detail(over: Partial<HandoffDetail> = {}): HandoffDetail {
  return {
    id: 1,
    title: 'T',
    notes: 'n',
    links: [],
    state: 'ai_drafted',
    question_count: 0,
    unanswered_count: 0,
    last_event: null,
    last_actor: null,
    role: 'sender',
    sender: 'alice',
    receiver: 'bob',
    created_at: '2026-01-01T00:00:00Z',
    updated_at: '2026-01-01T00:00:00Z',
    brief: {
      version: 1,
      source: 'ai',
      created_at: '2026-01-01T00:00:00Z',
      content: {
        progress: 'p',
        decisions: ['d1'],
        remaining_tasks: ['r1'],
        blockers: [],
        references: [{ url: 'https://github.com/a/b/pull/1', title: null, note: null }],
        gaps: ['content not fetched: https://github.com/a/b/pull/1', 'no tests described'],
      },
    },
    questions: [],
    restatements: [],
    confirmations: [],
    transitions: [],
    available_events: ['draft', 'approve'],
    available_actions: ['edit_brief'],
    ...over,
  }
}

export function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
}

export function apiError(status: number, code: string, message = code, details: unknown = null) {
  return jsonResponse({ error: { code, message, details } }, status)
}

/**
 * Stubs global fetch with a route table keyed by `METHOD /path`. Values are JSON bodies or Responses,
 * looked up per call so a test can change them midway. Unlisted routes answer 500 `unmocked`.
 */
export function stubFetch(routes: Record<string, unknown>) {
  const f = vi.fn<typeof fetch>(async (input, init) => {
    const key = `${init?.method ?? 'GET'} ${new URL(String(input)).pathname}`
    const r = key in routes ? routes[key] : apiError(500, 'unmocked', key)
    return r instanceof Response ? r.clone() : jsonResponse(r)
  })
  vi.stubGlobal('fetch', f)
  return f
}

/** Calls to `METHOD /path` the stub has seen. */
export function callsTo(f: ReturnType<typeof stubFetch>, key: string) {
  return f.mock.calls.filter(([input, init]) => `${init?.method ?? 'GET'} ${new URL(String(input)).pathname}` === key)
}

export const queryPlugin: [typeof VueQueryPlugin, VueQueryPluginOptions] = [VueQueryPlugin, { queryClient }]

export function resetState() {
  setActivePinia(createPinia())
  localStorage.clear()
  queryClient.clear()
  useSessionStore().signIn({ username: 'alice', token: 't' })
}

/** Mounts `component` the way App.vue renders views: with the query client and inside a TooltipProvider. */
export function mountInApp(
  component: Component,
  { props = {}, plugins = [] }: { props?: Record<string, unknown>; plugins?: Array<Plugin> } = {},
) {
  const Host = defineComponent({ setup: () => () => h(TooltipProvider, () => h(component, props)) })
  return mount(Host, { global: { plugins: [queryPlugin, ...plugins] } })
}

/** Let fetches resolve and vue-query (which batches with setTimeout) publish the results. */
export async function settle() {
  await flushPromises()
  await flushPromises()
}

/** Mounts `child` under a host that provides useHandoff(id), as HandoffView does. */
export async function mountWithHandoff(child: Component | null = null, id = 1) {
  let handoff: Handoff | undefined
  const Host = defineComponent({
    setup() {
      handoff = useHandoff(ref(id))
      provide(HANDOFF, handoff)
      return () => h(TooltipProvider, () => (child ? h(child) : null))
    },
  })
  const w = mount(Host, { global: { plugins: [queryPlugin] } })
  await settle()
  if (!handoff) {
    throw new Error('host did not set up')
  }
  return { w, handoff }
}
