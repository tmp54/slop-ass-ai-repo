<script setup lang="ts">
import { CircleCheckIcon, HourglassIcon, SparklesIcon, UndoDotIcon } from '@lucide/vue'
import { computed, ref, useTemplateRef } from 'vue'

import { Alert, AlertDescription, AlertTitle } from '@components/ui/alert'
import { Badge } from '@components/ui/badge'
import { Button } from '@components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@components/ui/card'
import { Field, FieldDescription, FieldError, FieldLabel } from '@components/ui/field'
import { Spinner } from '@components/ui/spinner'
import { injectHandoff } from '@composables/useHandoff'
import { cn } from '@utils/cn'
import { formatDateTime, formatRelative } from '@utils/date'
import { scrollToTop } from '@utils/scroll'
import { actorName } from '@utils/state'
import { upperFirst } from '@utils/text'

import MarkdownTextarea from './MarkdownTextarea.vue'
import MarkdownView from './MarkdownView.vue'

const handoff = injectHandoff()
// `you` for the viewer, `@username` for the other side.
const sender = computed(() => (handoff.detail ? actorName('sender', handoff.detail) : ''))
const receiver = computed(() => (handoff.detail ? actorName('receiver', handoff.detail) : ''))
const root = useTemplateRef<HTMLElement>('root')
defineExpose({
  /** Scrolls the panel into view and puts the cursor in the restatement field. */
  reveal() {
    if (root.value) {
      scrollToTop(root.value)
      root.value.querySelector('textarea')?.focus({ preventScroll: true })
    }
  },
})
const text = ref('')
const err = ref<string | null>(null)
const sending = ref(false)

// Newest first: the attempt that matters now is on top.
const attempts = computed(() =>
  (handoff.detail?.restatements ?? []).toReversed().map((r, i, all) => ({
    ...r,
    n: all.length - i,
    response: handoff.detail?.confirmations.find((c) => c.restatement_id === r.id) ?? null,
  })),
)

async function submit() {
  if (!text.value.trim()) {
    err.value = 'Write your restatement of the next steps first.'
    return
  }
  err.value = null
  sending.value = true
  if (await handoff.restate(text.value.trim())) {
    text.value = ''
  }
  sending.value = false
}
</script>

<template>
  <section ref="root" aria-labelledby="r-h" class="scroll-mt-20">
    <Card class="h-full">
      <CardHeader>
        <CardTitle>
          <h2 id="r-h" class="text-lg font-semibold">Restatement</h2>
        </CardTitle>
        <CardDescription>
          {{ receiver === 'you' ? 'Your' : `${receiver}’s` }} own words for the next steps. The AI compares them with
          the brief to catch misunderstandings.
        </CardDescription>
      </CardHeader>
      <CardContent class="flex flex-col divide-y">
        <form v-if="handoff.can('restate') || sending" class="pb-6" @submit.prevent="submit">
          <Field :data-invalid="!!err">
            <FieldLabel for="restate-text">
              {{ attempts.length ? 'Write a revised restatement' : 'Restate the next steps in your own words' }}
            </FieldLabel>
            <MarkdownTextarea
              id="restate-text"
              v-model="text"
              class="min-h-32"
              placeholder="First I will…, then…"
              :aria-invalid="!!err"
              aria-describedby="restate-d restate-e"
            />
            <FieldError v-if="err" id="restate-e">{{ err }}</FieldError>
            <FieldDescription id="restate-d">
              Explain what you will do and why. {{ sender }} sees it next to the AI’s check.
            </FieldDescription>
            <Button type="submit" class="self-start" :disabled="handoff.busy" data-test="restate">
              <Spinner v-if="sending" data-icon="inline-start" />
              {{ sending ? 'Checking with AI…' : 'Submit restatement' }}
            </Button>
          </Field>
        </form>

        <article
          v-for="(r, i) in attempts"
          :key="r.id"
          :class="cn('flex flex-col gap-4 py-6 first:pt-0 last:pb-0', i > 0 && 'text-muted-foreground')"
          data-test="restatement"
        >
          <header class="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
            <Badge v-if="attempts.length > 1" :variant="i === 0 ? 'secondary' : 'outline'">
              {{ i === 0 ? 'Latest' : `Attempt ${r.n}` }}
            </Badge>
            <span>
              Based on brief v{{ r.brief_version }} ·
              <time :datetime="r.created_at" :title="formatDateTime(r.created_at)">
                {{ formatRelative(r.created_at) }}
              </time>
            </span>
          </header>
          <MarkdownView :source="r.text" />

          <Alert role="note" class="border-ai/20 bg-ai/5 text-ai">
            <SparklesIcon />
            <AlertTitle>
              {{
                r.misunderstandings.length
                  ? `The AI found ${r.misunderstandings.length} possible misunderstanding${r.misunderstandings.length === 1 ? '' : 's'}`
                  : 'The AI found no misunderstandings'
              }}
            </AlertTitle>
            <AlertDescription v-if="r.misunderstandings.length">
              <ul class="flex list-disc flex-col gap-1 pl-5">
                <li v-for="(m, j) in r.misunderstandings" :key="j"><MarkdownView :source="m" inline /></li>
              </ul>
            </AlertDescription>
          </Alert>

          <Alert
            v-if="r.response"
            :class="
              r.response.accepted
                ? 'border-success/30 bg-success/10 text-success'
                : 'border-warning/30 bg-warning/10 text-warning'
            "
            data-test="response"
          >
            <!-- Colour goes on the Alert: it forces its icon to currentColor, so the icon matches the title. -->
            <CircleCheckIcon v-if="r.response.accepted" />
            <UndoDotIcon v-else />
            <AlertTitle>
              {{ r.response.accepted ? `Confirmed by ${sender}` : `${upperFirst(sender)} requested a revision` }}
            </AlertTitle>
            <AlertDescription v-if="r.response.comment" class="text-foreground">
              <MarkdownView :source="r.response.comment" />
            </AlertDescription>
          </Alert>
          <p
            v-else-if="i === 0 && handoff.detail?.state === 'receiver_restated' && !handoff.events.includes('confirm')"
            class="flex items-center gap-1.5 text-sm text-muted-foreground"
          >
            <HourglassIcon class="size-3.5" aria-hidden="true" />
            Waiting for {{ sender }}’s review.
          </p>
        </article>
      </CardContent>
    </Card>
  </section>
</template>
