<script setup lang="ts">
import { CheckIcon } from '@lucide/vue'
import { computed } from 'vue'

import type { HandoffState } from '@api/generated/handoff.schemas'
import { cn } from '@utils/cn'
import { STATE_LABEL, STATE_ORDER } from '@utils/state'

const props = defineProps<{ state: HandoffState }>()
const idx = computed(() => STATE_ORDER.indexOf(props.state))
</script>

<template>
  <nav aria-label="Handoff progress">
    <!-- Narrow screens: one line and a bar instead of six labels. -->
    <div class="flex flex-col gap-2 sm:hidden">
      <p class="text-sm">
        <span class="text-muted-foreground">Step {{ idx + 1 }} of {{ STATE_ORDER.length }}:</span>
        <span class="font-medium">{{ STATE_LABEL[state] }}</span>
      </p>
      <div class="flex gap-1" aria-hidden="true">
        <span
          v-for="(s, i) in STATE_ORDER"
          :key="s"
          :class="cn('h-1.5 flex-1 rounded-full bg-border', i <= idx && 'bg-primary')"
        ></span>
      </div>
    </div>
    <ol class="hidden items-start sm:flex">
      <li
        v-for="(s, i) in STATE_ORDER"
        :key="s"
        :aria-current="i === idx ? 'step' : undefined"
        class="relative flex flex-1 flex-col items-center gap-2 text-center"
      >
        <span
          v-if="i > 0"
          :class="cn('absolute top-3.5 right-1/2 h-0.5 w-full -translate-y-1/2 bg-border', i <= idx && 'bg-primary')"
          aria-hidden="true"
        ></span>
        <span
          :class="
            cn(
              'relative z-10 flex size-7 items-center justify-center rounded-full border-2 border-border bg-card text-xs font-semibold text-muted-foreground tabular-nums',
              i < idx && 'border-primary bg-primary text-primary-foreground',
              i === idx && 'border-primary text-primary ring-4 ring-primary/15',
            )
          "
        >
          <CheckIcon v-if="i < idx" class="size-3.5" aria-hidden="true" />
          <template v-else>{{ i + 1 }}</template>
        </span>
        <span
          :class="cn('px-1 text-xs leading-tight text-muted-foreground', i === idx && 'font-medium text-foreground')"
        >
          {{ STATE_LABEL[s] }}
          <span v-if="i < idx" class="sr-only">(done)</span>
        </span>
      </li>
    </ol>
  </nav>
</template>
