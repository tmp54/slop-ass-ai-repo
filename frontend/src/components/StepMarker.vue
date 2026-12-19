<script setup lang="ts">
import { CheckIcon } from '@lucide/vue'

import { cn } from '@utils/cn'

/** The numbered circle of a step: a check mark once done, a ring while current. */
defineProps<{ n: number; status: 'done' | 'current' | 'todo' }>()
</script>

<template>
  <span
    :class="
      cn(
        'relative z-10 flex size-7 shrink-0 items-center justify-center rounded-full border-2 border-border bg-card text-xs font-semibold text-muted-foreground tabular-nums',
        status === 'done' && 'border-primary bg-primary text-primary-foreground',
        status === 'current' && 'border-primary text-primary ring-4 ring-primary/15',
      )
    "
  >
    <CheckIcon v-if="status === 'done'" class="size-3.5" aria-hidden="true" />
    <template v-else>{{ n }}</template>
  </span>
</template>
