<script setup lang="ts">
import { CheckIcon } from '@lucide/vue'
import { computed } from 'vue'

import type { HandoffState } from '@api/generated/handoff.schemas'
import { cn } from '@utils/cn'
import { STATE_LABEL, STATE_ORDER } from '@utils/state'

const props = defineProps<{ state: HandoffState }>()
const actionLabel: Record<HandoffState, string> = {
  submitted: 'Submission',
  ai_drafted: 'AI drafting',
  sender_approved: 'Sender approval',
  receiver_restated: 'Receiver restatement',
  completed: 'Sender confirmation',
}
const activeIndex = computed(() => STATE_ORDER.indexOf(props.state) + 1)
const activeState = computed(() => STATE_ORDER[activeIndex.value])
</script>

<template>
  <nav aria-label="Handoff progress">
    <!-- Narrow screens: one line and a bar instead of the full list. -->
    <div class="flex flex-col gap-2 sm:hidden">
      <p v-if="activeState" aria-current="step" class="text-sm">
        <span class="text-muted-foreground">Step {{ activeIndex + 1 }} of {{ STATE_ORDER.length }}:</span>
        {{ ' ' }}
        <span class="font-medium">{{ actionLabel[activeState] }}</span>
      </p>
      <p v-else>{{ STATE_LABEL.completed }}</p>
      <div class="flex gap-1" aria-hidden="true">
        <span
          v-for="(s, i) in STATE_ORDER"
          :key="s"
          :class="
            cn(
              'h-1.5 flex-1 rounded-full bg-border',
              i < activeIndex && 'bg-primary',
              i === activeIndex && 'bg-card ring-1 ring-primary',
            )
          "
        ></span>
      </div>
    </div>
    <ol class="hidden items-start sm:flex">
      <li
        v-for="(s, i) in STATE_ORDER"
        :key="s"
        :aria-current="i === activeIndex ? 'step' : undefined"
        class="relative flex flex-1 flex-col items-center gap-2 text-center"
      >
        <span
          v-if="i > 0"
          :class="
            cn('absolute top-3.5 right-1/2 h-0.5 w-full -translate-y-1/2 bg-border', i <= activeIndex && 'bg-primary')
          "
          aria-hidden="true"
        ></span>
        <span
          :class="
            cn(
              'relative z-10 flex size-7 items-center justify-center rounded-full border-2 border-border bg-card text-xs font-semibold text-muted-foreground tabular-nums',
              i < activeIndex && 'border-primary bg-primary text-primary-foreground',
              i === activeIndex && 'border-primary text-primary ring-4 ring-primary/15',
            )
          "
        >
          <CheckIcon v-if="i < activeIndex" class="size-3.5" aria-hidden="true" />
          <template v-else>{{ i + 1 }}</template>
        </span>
        <span
          :class="
            cn('px-1 text-xs leading-tight text-muted-foreground', i === activeIndex && 'font-medium text-foreground')
          "
        >
          {{ i < activeIndex ? STATE_LABEL[s] : actionLabel[s] }}
          <span v-if="i < activeIndex" class="sr-only">(done)</span>
        </span>
      </li>
    </ol>
  </nav>
</template>
