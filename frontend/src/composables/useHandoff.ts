import { useQueryClient } from '@tanstack/vue-query'
import type { InjectionKey, Ref } from 'vue'
import { computed, inject, reactive, ref, watch } from 'vue'

import { ApiError, describeError } from '../api/client'
import {
  getGetHandoffQueryKey,
  getHandoff,
  useAnswerQuestion,
  useApprove,
  useAskQuestion,
  useComplete,
  useConfirm,
  useEditBrief,
  useGetHandoff,
  useRedraft,
  useRequestRevision,
  useRestate,
} from '../api/generated/handoff'
import type { BriefContent, HandoffAction, HandoffDetail, HandoffEvent } from '../api/generated/handoff.schemas'

export const POLL_INTERVAL_MS = 5000

/** One handoff's server state and mutations. HandoffView creates it and provides it to its panels. */
export function useHandoff(id: Ref<number>) {
  const queryClient = useQueryClient()
  const query = useGetHandoff(id, { query: { refetchInterval: POLL_INTERVAL_MS } })
  const busy = ref(false)
  const error = ref<unknown>(null)
  watch(id, () => {
    error.value = null
  })

  const detail = computed(() => query.data.value ?? null)
  const events = computed(() => detail.value?.available_events ?? [])
  const actions = computed(() => detail.value?.available_actions ?? [])

  /** Run a mutation and put the handoff it returns in the cache. */
  async function run(fn: () => Promise<HandoffDetail>): Promise<boolean> {
    busy.value = true
    error.value = null
    try {
      const d = await fn()
      const queryKey = getGetHandoffQueryKey(d.id)
      await queryClient.cancelQueries({ queryKey }) // a poll still in flight would overwrite d with older data
      queryClient.setQueryData(queryKey, d)
      return true
    } catch (error_) {
      error.value = error_
      return false
    } finally {
      busy.value = false
    }
  }

  const draftM = useRedraft()
  const editM = useEditBrief()
  const approveM = useApprove()
  const restateM = useRestate()
  const revisionM = useRequestRevision()
  const confirmM = useConfirm()
  const completeM = useComplete()
  const askM = useAskQuestion()
  const answerM = useAnswerQuestion()

  return reactive({
    detail,
    busy,
    events,
    isLoading: query.isPending,
    loadError: computed(() => (query.error.value ? describeError(query.error.value) : null)),
    errorMessage: computed(() => (error.value ? describeError(error.value) : null)),
    aiUnavailable: computed(() => error.value instanceof ApiError && error.value.code === 'ai_unavailable'),
    can: (name: HandoffEvent | HandoffAction) =>
      !busy.value && [...events.value, ...actions.value].some((n) => n === name),
    refetch: () => query.refetch(),
    redraft: () => run(() => draftM.mutateAsync({ handoffId: id.value })),
    saveBrief: (data: BriefContent) => run(() => editM.mutateAsync({ handoffId: id.value, data })),
    approve: () => run(() => approveM.mutateAsync({ handoffId: id.value })),
    restate: (text: string) => run(() => restateM.mutateAsync({ handoffId: id.value, data: { text } })),
    requestRevision: (comment: string) => run(() => revisionM.mutateAsync({ handoffId: id.value, data: { comment } })),
    confirm: (comment: string | null) => run(() => confirmM.mutateAsync({ handoffId: id.value, data: { comment } })),
    complete: () => run(() => completeM.mutateAsync({ handoffId: id.value })),
    // These return the question, not the handoff, so refetch the handoff afterwards.
    ask: (text: string) =>
      run(async () => {
        await askM.mutateAsync({ handoffId: id.value, data: { text } })
        return getHandoff(id.value)
      }),
    answer: (questionId: number, answer: string) =>
      run(async () => {
        await answerM.mutateAsync({ handoffId: id.value, questionId, data: { answer } })
        return getHandoff(id.value)
      }),
  })
}

export type Handoff = ReturnType<typeof useHandoff>
export const HANDOFF: InjectionKey<Handoff> = Symbol('handoff')

export function injectHandoff(): Handoff {
  const handoff = inject(HANDOFF)
  if (!handoff) {
    throw new Error('injectHandoff() must be used inside HandoffView')
  }
  return handoff
}
