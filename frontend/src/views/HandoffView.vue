<script setup lang="ts">
import { ArrowDownIcon, FileClockIcon, LockIcon, PencilIcon, RefreshCwIcon, SendIcon, SparklesIcon } from '@lucide/vue'
import { computed, provide, ref, toRef, useTemplateRef, watch, watchEffect } from 'vue'
import { toast } from 'vue-sonner'

import { describeError } from '@api/client'
import type { BriefContent } from '@api/generated/handoff.schemas'
import BriefEditor from '@components/BriefEditor.vue'
import BriefView from '@components/BriefView.vue'
import ConfirmDialog from '@components/ConfirmDialog.vue'
import ErrorAlert from '@components/ErrorAlert.vue'
import ErrorState from '@components/ErrorState.vue'
import HistoryList from '@components/HistoryList.vue'
import NextStep from '@components/NextStep.vue'
import NotesCard from '@components/NotesCard.vue'
import QuestionsPanel from '@components/QuestionsPanel.vue'
import RestatementPanel from '@components/RestatementPanel.vue'
import SenderActions from '@components/SenderActions.vue'
import StateBadge from '@components/StateBadge.vue'
import StatusStepper from '@components/StatusStepper.vue'
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from '@components/ui/breadcrumb'
import { Button } from '@components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@components/ui/card'
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@components/ui/empty'
import { Skeleton } from '@components/ui/skeleton'
import { Spinner } from '@components/ui/spinner'
import { Tooltip, TooltipContent, TooltipTrigger } from '@components/ui/tooltip'
import { HANDOFF, useHandoff } from '@composables/useHandoff'
import { formatDateTime, formatRelative } from '@utils/date'
import { EVENT_LABEL, STATE_ORDER, actorName, nextStep } from '@utils/state'
import { handle } from '@utils/text'

const props = defineProps<{ id: number }>()
const handoff = useHandoff(toRef(props, 'id'))
provide(HANDOFF, handoff)
const editing = ref(false)
const drafting = ref(false)
const restatePanel = useTemplateRef('restatePanel')
const questionsPanel = useTemplateRef('questionsPanel')

const d = computed(() => handoff.detail)
const isSender = computed(() => d.value?.role === 'sender')
const step = computed(() => (d.value ? nextStep(d.value.role, d.value) : null))
const unanswered = computed(() => d.value?.questions.filter((q) => q.answer === null).length ?? 0)
// The sender reviews the restatement next to the brief it restates.
const comparing = computed(() => isSender.value && d.value?.state === 'receiver_restated' && !!d.value.brief)
const completedAt = computed(() => d.value?.transitions.findLast((t) => t.to_state === 'completed')?.created_at)

watch(
  () => props.id,
  () => {
    editing.value = false
  },
)
watchEffect(() => {
  document.title = d.value ? `${d.value.title} · Handoff` : 'Handoff'
})

// Tell the viewer when the other side moves the handoff on; their own actions already got a toast.
const activity = computed(() =>
  d.value
    ? {
        id: d.value.id,
        transitions: d.value.transitions.length,
        questions: d.value.questions.length,
        answered: d.value.questions.length - unanswered.value,
      }
    : null,
)
watch(activity, (now, before) => {
  if (!now || !before || now.id !== before.id || !d.value) {
    return
  }
  const last = d.value.transitions.at(-1)
  if (now.transitions > before.transitions && last && last.actor !== 'ai' && last.actor !== d.value.role) {
    toast.info(`${actorName(last.actor, d.value)} ${EVENT_LABEL[last.event]}`)
  } else if (isSender.value && now.questions > before.questions) {
    toast.info(`${handle(d.value.receiver)} asked a question`)
  } else if (!isSender.value && now.answered > before.answered) {
    toast.info(`${handle(d.value.sender)} answered your question`)
  }
})

async function redraft() {
  editing.value = false
  drafting.value = true
  await handoff.redraft()
  drafting.value = false
}
async function save(c: BriefContent) {
  if (await handoff.saveBrief(c)) {
    editing.value = false
  }
}
</script>

<template>
  <div v-if="!d && handoff.isLoading" class="flex flex-col gap-6" aria-busy="true">
    <span class="sr-only" role="status">Loading handoff…</span>
    <Skeleton class="h-4 w-32" />
    <div class="flex flex-col gap-3">
      <Skeleton class="h-8 w-2/3" />
      <Skeleton class="h-4 w-1/3" />
    </div>
    <Skeleton class="h-14 w-full" />
    <Skeleton class="h-32 w-full rounded-xl" />
    <div class="grid gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
      <Skeleton class="h-96 rounded-xl" />
      <div class="flex flex-col gap-6">
        <Skeleton class="h-40 rounded-xl" />
        <Skeleton class="h-56 rounded-xl" />
      </div>
    </div>
  </div>

  <ErrorState
    v-else-if="!d"
    :error="handoff.loadError"
    what="handoff"
    :retrying="handoff.isFetching"
    @retry="handoff.refetch()"
  />

  <div v-else class="flex flex-col gap-6 motion-safe:animate-in motion-safe:fade-in-0">
    <header class="flex flex-col gap-3">
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbLink as-child>
              <RouterLink to="/handoffs">Handoffs</RouterLink>
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage class="tabular-nums">#{{ d.id }}</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>
      <div class="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
        <h1 class="min-w-0 font-heading text-2xl font-semibold tracking-tight break-words sm:text-3xl">
          {{ d.title }}
        </h1>
        <div class="flex items-center gap-2 empty:hidden sm:mt-1.5">
          <!-- Until completion the stepper shows the state; afterwards this badge does. -->
          <StateBadge v-if="d.state === 'completed'" :state="d.state" data-test="state" />
          <Tooltip v-if="handoff.loadError">
            <TooltipTrigger as-child>
              <span
                role="status"
                tabindex="0"
                class="flex items-center gap-2 rounded-full border border-warning/30 bg-warning/10 px-2.5 py-1 text-xs font-medium text-warning"
              >
                <RefreshCwIcon class="size-3 motion-safe:animate-spin" aria-hidden="true" />
                Reconnecting…
              </span>
            </TooltipTrigger>
            <TooltipContent>Live updates paused: {{ describeError(handoff.loadError) }}</TooltipContent>
          </Tooltip>
        </div>
      </div>
      <div class="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-muted-foreground">
        <span data-test="participants">
          {{ d.role === 'sender' ? `To ${handle(d.receiver)}` : `From ${handle(d.sender)}` }}
        </span>
        <span aria-hidden="true">·</span>
        <span>
          Created
          <time :datetime="d.created_at" :title="formatDateTime(d.created_at)">{{ formatRelative(d.created_at) }}</time>
        </span>
        <span aria-hidden="true">·</span>
        <span v-if="completedAt">
          Completed
          <time :datetime="completedAt" :title="formatDateTime(completedAt)">{{ formatRelative(completedAt) }}</time>
        </span>
        <span v-else>
          Updated
          <time :datetime="d.updated_at" :title="formatDateTime(d.updated_at)">{{ formatRelative(d.updated_at) }}</time>
        </span>
      </div>
    </header>

    <StatusStepper v-if="d.state !== 'completed'" :state="d.state" />

    <NextStep v-if="step" :step="step">
      <template v-if="isSender && d.state === 'submitted'">
        <Button data-test="retry-draft-main" :disabled="!handoff.can('draft')" @click="redraft">
          <Spinner v-if="drafting" data-icon="inline-start" />
          <SparklesIcon v-else data-icon="inline-start" />
          {{ drafting ? 'Drafting…' : 'Draft brief with AI' }}
        </Button>
      </template>
      <p v-else-if="isSender && d.state === 'ai_drafted' && editing" class="text-sm font-medium">
        Save or cancel your edits below to approve the brief.
      </p>
      <template v-else-if="isSender && d.state === 'ai_drafted'">
        <ConfirmDialog
          title="Approve and share the brief?"
          :description="`${handle(d.receiver)} will be able to read it, and you won’t be able to edit it any more.`"
          action="Approve and share"
          @confirm="handoff.approve()"
        >
          <Button :disabled="!handoff.can('approve')" data-test="approve">
            <Spinner v-if="handoff.busy && !drafting" data-icon="inline-start" />
            <SendIcon v-else data-icon="inline-start" />
            Approve and share
          </Button>
        </ConfirmDialog>
        <Button variant="outline" :disabled="!handoff.can('edit_brief')" data-test="edit" @click="editing = true">
          <PencilIcon data-icon="inline-start" />
          Edit brief
        </Button>
        <ConfirmDialog
          title="Replace the draft with a new one?"
          description="The AI writes a fresh brief from your notes. The current version, including your edits, stays in the history but is no longer shown."
          action="Redraft"
          @confirm="redraft"
        >
          <Button variant="ghost" :disabled="!handoff.can('draft')" data-test="redraft">
            <Spinner v-if="drafting" data-icon="inline-start" />
            <RefreshCwIcon v-else data-icon="inline-start" />
            Redraft with AI
          </Button>
        </ConfirmDialog>
      </template>
      <SenderActions v-else-if="isSender && d.state === 'receiver_restated'" />
      <Button
        v-else-if="isSender && d.state === 'sender_approved' && unanswered"
        variant="outline"
        @click="questionsPanel?.reveal()"
      >
        <ArrowDownIcon data-icon="inline-start" />
        Go to questions
      </Button>
      <Button v-else-if="!isSender && d.state === 'sender_approved'" variant="outline" @click="restatePanel?.reveal()">
        <ArrowDownIcon data-icon="inline-start" />
        Write your restatement
      </Button>
    </NextStep>

    <ErrorAlert :message="handoff.errorMessage" title="That didn’t work" @dismiss="handoff.clearError()">
      <Button
        v-if="handoff.aiUnavailable && isSender && handoff.can('draft')"
        variant="outline"
        size="sm"
        data-test="retry-draft"
        @click="redraft"
      >
        <RefreshCwIcon data-icon="inline-start" />
        Retry AI draft
      </Button>
    </ErrorAlert>

    <!-- Grid rows stretch, so the brief and the restatement end level with each other. -->
    <div v-if="comparing && d.brief" class="grid gap-6 lg:grid-cols-2" data-test="compare">
      <BriefView :brief="d.brief" :sender="actorName('sender', d)" />
      <RestatementPanel />
    </div>

    <div class="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
      <div class="flex min-w-0 flex-col gap-6">
        <template v-if="!comparing">
          <Card v-if="drafting" aria-busy="true" data-test="drafting">
            <CardHeader>
              <CardTitle>
                <h2 class="flex items-center gap-2 text-lg font-semibold">
                  <Spinner class="text-ai" />
                  The AI is drafting the brief
                </h2>
              </CardTitle>
              <CardDescription role="status">
                Reading your notes and linked PRs and issues. This can take up to a minute.
              </CardDescription>
            </CardHeader>
            <CardContent class="flex flex-col gap-3">
              <Skeleton class="h-16 w-full" />
              <Skeleton class="h-4 w-1/4" />
              <Skeleton class="h-4 w-3/4" />
              <Skeleton class="h-4 w-2/3" />
              <Skeleton class="h-4 w-1/4" />
              <Skeleton class="h-4 w-1/2" />
            </CardContent>
          </Card>
          <!-- Not handoff.can(): it is false while a request runs, which would unmount the editor and its unsaved text mid-save -->
          <BriefEditor
            v-else-if="d.brief && editing && d.available_actions.includes('edit_brief')"
            :content="d.brief.content"
            :version="d.brief.version"
            :source="d.brief.source"
            :busy="handoff.busy"
            @save="save"
            @cancel="editing = false"
          />
          <BriefView v-else-if="d.brief" :brief="d.brief" :sender="actorName('sender', d)" />
          <Empty v-else-if="isSender" class="rounded-xl border bg-card" data-test="draft-missing">
            <EmptyHeader>
              <EmptyMedia variant="icon" class="bg-warning/10 text-warning"><FileClockIcon /></EmptyMedia>
              <EmptyTitle>No brief yet</EmptyTitle>
              <EmptyDescription>
                The AI draft isn’t available. Use “Draft brief with AI” above to try again.
              </EmptyDescription>
            </EmptyHeader>
          </Empty>
          <Empty v-else class="rounded-xl border bg-card" data-test="brief-pending">
            <EmptyHeader>
              <EmptyMedia variant="icon"><LockIcon /></EmptyMedia>
              <EmptyTitle>The brief isn’t shared yet</EmptyTitle>
              <EmptyDescription>
                {{ handle(d.sender) }} is still reviewing the AI draft. It appears here as soon as they approve it.
              </EmptyDescription>
            </EmptyHeader>
          </Empty>
          <RestatementPanel v-if="isSender ? d.restatements.length : d.brief" ref="restatePanel" />
        </template>
        <QuestionsPanel v-if="isSender ? STATE_ORDER.indexOf(d.state) >= 2 : d.brief" ref="questionsPanel" />
      </div>

      <aside class="flex flex-col gap-6" aria-label="Handoff details">
        <NotesCard v-if="d.notes !== null" :notes="d.notes" :links="d.links" :sender="actorName('sender', d)" />
        <HistoryList :handoff="d" />
      </aside>
    </div>
  </div>
</template>
