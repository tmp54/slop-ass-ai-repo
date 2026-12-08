<script setup lang="ts">
import { HourglassIcon, MousePointerClickIcon } from '@lucide/vue'

import { cn } from '@utils/cn'
import type { NextStep } from '@utils/state'

import MarkdownView from './MarkdownView.vue'

defineProps<{ step: NextStep }>()
const ICON = { action: MousePointerClickIcon, waiting: HourglassIcon }
</script>

<template>
  <section
    aria-labelledby="next-h"
    aria-live="polite"
    data-test="next-step"
    :data-tone="step.tone"
    :class="
      cn(
        'flex flex-col gap-4 rounded-xl border p-4 sm:flex-row sm:items-start sm:p-5',
        step.tone === 'action' && 'border-primary/30 bg-accent',
        step.tone === 'waiting' && 'bg-card',
      )
    "
  >
    <span
      :class="
        cn(
          'flex size-10 shrink-0 items-center justify-center rounded-lg',
          step.tone === 'action' && 'bg-primary text-primary-foreground',
          step.tone === 'waiting' && 'bg-muted text-muted-foreground',
        )
      "
      aria-hidden="true"
    >
      <component :is="ICON[step.tone]" class="size-5" />
    </span>
    <div class="flex min-w-0 flex-1 flex-col gap-1">
      <h2 id="next-h" class="font-heading text-lg leading-snug font-semibold">{{ step.title }}</h2>
      <p class="text-sm text-muted-foreground" data-test="waiting">{{ step.description }}</p>
      <blockquote v-if="step.quote" class="border-l-2 pl-3 text-sm font-medium" data-test="revision-comment">
        <MarkdownView :source="step.quote" />
      </blockquote>
      <!-- The slot is always passed but may render only a v-if comment; :empty ignores comments. -->
      <div class="mt-3 flex flex-wrap gap-2 empty:hidden">
        <slot />
      </div>
    </div>
  </section>
</template>
