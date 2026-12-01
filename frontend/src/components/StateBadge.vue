<script setup lang="ts">
import type { HandoffState } from '@api/generated/handoff.schemas'
import { Badge } from '@components/ui/badge'
import { cn } from '@utils/cn'
import { STATE_LABEL } from '@utils/state'

defineProps<{ state: HandoffState }>()
</script>

<template>
  <Badge
    variant="outline"
    :class="
      cn(
        'gap-1.5 bg-card',
        state === 'completed' && 'border-success/30 bg-success/10 text-success',
        state === 'submitted' && 'border-warning/30 bg-warning/10 text-warning',
      )
    "
  >
    <span class="size-1.5 rounded-full bg-current" aria-hidden="true"></span>
    {{ STATE_LABEL[state] }}
  </Badge>
</template>
