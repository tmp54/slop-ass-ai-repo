<script setup lang="ts">
import { CircleHelpIcon, SparklesIcon, Undo2Icon, UserIcon } from '@lucide/vue'
import { useQueryClient } from '@tanstack/vue-query'
import { useMediaQuery } from '@vueuse/core'
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'

import { getGetHandoffQueryKey } from '@api/generated/handoff'
import type { HandoffDetail } from '@api/generated/handoff.schemas'
import { Badge } from '@components/ui/badge'
import { Button } from '@components/ui/button'
import {
  Dialog,
  DialogDescription,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@components/ui/dialog'
import { cn } from '@utils/cn'
import { PART_LABEL, STAGES, currentStage } from '@utils/workflow'

import StepMarker from './StepMarker.vue'

/**
 * An overview of the whole handoff, open from the header on every page. On a handoff's page it marks where that
 * handoff is. It only reads: the handoff comes from the cache the page has already filled, and nothing is sent.
 */
const route = useRoute()
const queryClient = useQueryClient()
const open = ref(false)
// Same breakpoint as the label's max-sm:sr-only, so the button's size and its label switch together.
const narrow = useMediaQuery('(width < 40rem)')

// Read when the guide is open, so it shows the state the page showed a moment ago
const here = computed(() => {
  const id = Number(route.params.id)
  if (!open.value || !Number.isInteger(id)) {
    return null
  }
  return currentStage(queryClient.getQueryData<HandoffDetail>(getGetHandoffQueryKey(id))?.state)
})
</script>

<template>
  <Dialog v-model:open="open">
    <DialogTrigger as-child>
      <Button :size="narrow ? 'icon-sm' : 'sm'" variant="outline" data-test="workflow-guide">
        <CircleHelpIcon data-icon="inline-start" />
        <span class="max-sm:sr-only">Workflow guide</span>
      </Button>
    </DialogTrigger>
    <DialogContent class="flex max-h-[calc(100dvh-2rem)] flex-col sm:max-w-xl" data-test="workflow-guide-content">
      <DialogHeader>
        <DialogTitle>How a handoff works</DialogTitle>
        <DialogDescription>
          Six stages shared between the sender, the receiver and the AI. The AI drafts and compares; people decide.
        </DialogDescription>
      </DialogHeader>

      <!-- Only the stages scroll, so the title and the close button stay on screen. The side padding leaves room for
           the highlight, which reaches 12px past the list and would be cut off by the scrolling box. -->
      <div class="-mx-6 grid gap-4 overflow-y-auto px-6">
        <ol class="isolate flex flex-col">
          <li
            v-for="(s, i) in STAGES"
            :key="s.title"
            :aria-current="here === i ? 'step' : undefined"
            class="relative -mx-3 flex gap-3 px-3 py-2.5"
            data-test="stage"
          >
            <!-- The highlight is its own layer, so it adds no padding and the connector below stays under the circles. -->
            <span v-if="here === i" class="absolute inset-0 -z-10 rounded-lg bg-accent/60" aria-hidden="true"></span>
            <!-- From the bottom of this circle to the top of the next one: 0.625rem padding + 1.75rem circle. -->
            <span
              v-if="i < STAGES.length - 1"
              class="absolute top-[2.375rem] -bottom-2.5 left-[1.625rem] w-0.5 -translate-x-1/2 bg-border"
              aria-hidden="true"
            ></span>
            <StepMarker :n="i + 1" :status="here !== null && i < here ? 'done' : here === i ? 'current' : 'todo'" />
            <div class="flex min-w-0 flex-col gap-1">
              <p class="flex flex-wrap items-center gap-2">
                <span class="font-medium text-foreground">{{ s.title }}</span>
                <Badge
                  variant="outline"
                  :class="cn('gap-1', s.part === 'ai' && 'border-transparent bg-ai/10 text-ai')"
                  :data-part="s.part"
                >
                  <SparklesIcon v-if="s.part === 'ai'" data-icon="inline-start" aria-hidden="true" />
                  <UserIcon v-else data-icon="inline-start" aria-hidden="true" />
                  {{ PART_LABEL[s.part] }}
                </Badge>
                <span v-if="here === i" class="text-xs font-medium text-primary" data-test="here">You are here</span>
                <span v-else-if="here !== null && i < here" class="sr-only">(done)</span>
              </p>
              <p class="text-muted-foreground">{{ s.description }}</p>
            </div>
          </li>
        </ol>

        <section class="flex gap-3 rounded-lg border border-dashed p-3" data-test="revision-loop">
          <Undo2Icon class="mt-0.5 size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
          <div class="flex flex-col gap-1">
            <h3 class="font-medium text-foreground">The revision loop</h3>
            <p class="text-muted-foreground">
              If the restatement misses something, the sender asks for a revision with a comment. The handoff goes back
              to stage 4, the receiver restates again, the AI compares again, and the sender decides again. This repeats
              until the sender confirms.
            </p>
          </div>
        </section>
      </div>
    </DialogContent>
  </Dialog>
</template>
