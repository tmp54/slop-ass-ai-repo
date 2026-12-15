<script setup lang="ts">
import { CornerDownRightIcon, MessageCircleQuestionIcon, ReplyIcon, SendIcon } from '@lucide/vue'
import { computed, nextTick, reactive, ref, useTemplateRef } from 'vue'

import { Badge } from '@components/ui/badge'
import { Button } from '@components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@components/ui/card'
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@components/ui/empty'
import { Field, FieldError, FieldLabel } from '@components/ui/field'
import { Spinner } from '@components/ui/spinner'
import { injectHandoff } from '@composables/useHandoff'
import { formatDateTime, formatRelative } from '@utils/date'
import { scrollToTop } from '@utils/scroll'
import { actorName } from '@utils/state'
import { upperFirst } from '@utils/text'

import MarkdownTextarea from './MarkdownTextarea.vue'
import MarkdownView from './MarkdownView.vue'

const handoff = injectHandoff()
const isReceiver = computed(() => handoff.detail?.role === 'receiver')
// `you` for the viewer, `@username` for the other side.
const sender = computed(() => (handoff.detail ? actorName('sender', handoff.detail) : ''))
const receiver = computed(() => (handoff.detail ? actorName('receiver', handoff.detail) : ''))
const root = useTemplateRef<HTMLElement>('root')
defineExpose({
  /** Scrolls the panel into view and moves focus to it, so Tab continues with its first question. */
  reveal() {
    if (root.value) {
      scrollToTop(root.value)
      root.value.focus({ preventScroll: true })
    }
  },
})
const text = ref('')
const askError = ref<string | null>(null)
const answers = reactive<Record<number, string>>({})
const answerErrors = reactive<Record<number, string>>({})
const sending = ref<number | 'ask' | null>(null)
// Questions the sender opened an answer form for.
const answering = reactive(new Set<number>())

const questions = computed(() => handoff.detail?.questions ?? [])
const unanswered = computed(() => questions.value.filter((q) => q.answer === null).length)

async function ask() {
  if (!text.value.trim()) {
    askError.value = 'Enter a question.'
    return
  }
  askError.value = null
  sending.value = 'ask'
  if (await handoff.ask(text.value.trim())) {
    text.value = ''
  }
  sending.value = null
}
async function answer(id: number) {
  if (!answers[id]?.trim()) {
    answerErrors[id] = 'Enter an answer.'
    return
  }
  delete answerErrors[id]
  sending.value = id
  if (await handoff.answer(id, answers[id].trim())) {
    stopAnswer(id)
  }
  sending.value = null
}
async function startAnswer(id: number) {
  answering.add(id)
  await nextTick()
  document.getElementById(`ans-${id}`)?.focus()
}
function stopAnswer(id: number) {
  answering.delete(id)
  delete answers[id]
  delete answerErrors[id]
}
</script>

<template>
  <section ref="root" tabindex="-1" aria-labelledby="q-h" class="scroll-mt-20 outline-none">
    <Card>
      <CardHeader>
        <CardTitle>
          <h2 id="q-h" class="flex flex-wrap items-center gap-2 text-lg font-semibold">
            Questions
            <Badge variant="secondary" class="tabular-nums">{{ questions.length }}</Badge>
            <Badge v-if="unanswered" variant="outline" class="border-warning/30 bg-warning/10 text-warning">
              {{ unanswered }} unanswered
            </Badge>
          </h2>
        </CardTitle>
        <CardDescription>
          {{
            isReceiver
              ? `Ask ${sender} about anything in the brief that is unclear.`
              : `Questions from ${receiver} about the brief.`
          }}
        </CardDescription>
      </CardHeader>
      <CardContent class="flex flex-col gap-4">
        <Empty v-if="!questions.length" class="p-4" data-test="questions-empty">
          <EmptyHeader>
            <EmptyMedia variant="icon"><MessageCircleQuestionIcon /></EmptyMedia>
            <EmptyTitle class="text-base">No questions yet</EmptyTitle>
            <EmptyDescription>
              {{
                isReceiver
                  ? 'If something in the brief is unclear, ask before you restate the next steps.'
                  : handoff.can('answer_question')
                    ? `You’ll see ${receiver}’s questions here as they ask them.`
                    : `${receiver} did not ask any questions.`
              }}
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
        <ul v-else class="flex flex-col divide-y">
          <li
            v-for="q in questions"
            :key="q.id"
            class="flex flex-col gap-3 py-4 first:pt-0 last:pb-0"
            data-test="question"
          >
            <div class="flex flex-wrap items-start justify-between gap-2">
              <div class="flex min-w-0 flex-col gap-0.5">
                <MarkdownView :id="`q-${q.id}-text`" :source="q.text" class="font-medium" />
                <p class="text-xs text-muted-foreground">
                  {{ upperFirst(receiver) }} asked
                  <time :datetime="q.created_at" :title="formatDateTime(q.created_at)">
                    {{ formatRelative(q.created_at) }}
                  </time>
                </p>
              </div>
              <Badge
                :variant="q.answer !== null ? 'secondary' : 'outline'"
                :class="q.answer === null && 'border-warning/30 bg-warning/10 text-warning'"
                data-test="question-status"
              >
                {{ q.answer !== null ? 'Answered' : 'Unanswered' }}
              </Badge>
            </div>
            <div v-if="q.answer !== null" class="flex gap-2">
              <CornerDownRightIcon class="mt-0.5 size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
              <div class="flex min-w-0 flex-col gap-0.5">
                <MarkdownView :source="q.answer" class="text-sm" />
                <p v-if="q.answered_at" class="text-xs text-muted-foreground">
                  {{ upperFirst(sender) }} answered
                  <time :datetime="q.answered_at" :title="formatDateTime(q.answered_at)">
                    {{ formatRelative(q.answered_at) }}
                  </time>
                </p>
              </div>
            </div>
            <template v-else-if="handoff.can('answer_question') || sending === q.id">
              <form v-if="answering.has(q.id)" @submit.prevent="answer(q.id)">
                <Field :data-invalid="!!answerErrors[q.id]">
                  <FieldLabel :for="`ans-${q.id}`">Your answer</FieldLabel>
                  <MarkdownTextarea
                    :id="`ans-${q.id}`"
                    v-model="answers[q.id]"
                    :aria-invalid="!!answerErrors[q.id]"
                    :aria-describedby="`ans-${q.id}-e`"
                  />
                  <FieldError v-if="answerErrors[q.id]" :id="`ans-${q.id}-e`">{{ answerErrors[q.id] }}</FieldError>
                  <div class="flex flex-wrap gap-2">
                    <Button type="submit" :disabled="handoff.busy" data-test="send-answer">
                      <Spinner v-if="sending === q.id" data-icon="inline-start" />
                      <SendIcon v-else data-icon="inline-start" />
                      {{ sending === q.id ? 'Sending…' : 'Send answer' }}
                    </Button>
                    <Button type="button" variant="ghost" :disabled="sending === q.id" @click="stopAnswer(q.id)">
                      Cancel
                    </Button>
                  </div>
                </Field>
              </form>
              <Button
                v-else
                variant="outline"
                size="sm"
                class="self-start"
                :aria-describedby="`q-${q.id}-text`"
                data-test="start-answer"
                @click="startAnswer(q.id)"
              >
                <ReplyIcon data-icon="inline-start" />
                Answer
              </Button>
            </template>
            <p v-else-if="isReceiver" class="text-sm text-muted-foreground">Waiting for {{ sender }} to answer.</p>
          </li>
        </ul>
        <form v-if="handoff.can('ask_question') || sending === 'ask'" class="border-t pt-4" @submit.prevent="ask">
          <Field :data-invalid="!!askError">
            <FieldLabel for="q-new">Ask {{ sender }} a question</FieldLabel>
            <MarkdownTextarea
              id="q-new"
              v-model="text"
              placeholder="e.g. Is the retry logic in the PR final, or still under review?"
              :aria-invalid="!!askError"
              aria-describedby="q-new-e"
            />
            <FieldError v-if="askError" id="q-new-e">{{ askError }}</FieldError>
            <Button type="submit" class="self-start" :disabled="handoff.busy" data-test="ask">
              <Spinner v-if="sending === 'ask'" data-icon="inline-start" />
              <SendIcon v-else data-icon="inline-start" />
              {{ sending === 'ask' ? 'Sending…' : 'Ask question' }}
            </Button>
          </Field>
        </form>
      </CardContent>
    </Card>
  </section>
</template>
