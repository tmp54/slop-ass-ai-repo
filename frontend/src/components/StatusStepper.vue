<script setup lang="ts">
import { CheckIcon } from '@lucide/vue'
import { computed } from 'vue'

import type { HandoffState } from '@api/generated/handoff.schemas'
import { Badge } from '@components/ui/badge'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@components/ui/card'
import { STATE_LABEL, STATE_ORDER, STATE_WAITING } from '@utils/state'

const props = defineProps<{ state: HandoffState; pollError?: string | null }>()
const idx = computed(() => STATE_ORDER.indexOf(props.state))
</script>

<template>
  <Card role="region" aria-labelledby="status-h">
    <CardHeader>
      <CardTitle>
        <h2 id="status-h" class="flex items-center gap-2">
          Status:
          <Badge data-test="state">{{ STATE_LABEL[state] }}</Badge>
        </h2>
      </CardTitle>
      <CardDescription aria-live="polite" data-test="waiting">{{ STATE_WAITING[state] }}</CardDescription>
    </CardHeader>
    <CardContent class="flex flex-col gap-2">
      <ol class="flex flex-wrap gap-2" aria-label="Progress">
        <li v-for="(s, i) in STATE_ORDER" :key="s" :aria-current="i === idx ? 'step' : undefined">
          <Badge :variant="i < idx ? 'secondary' : i === idx ? 'default' : 'outline'">
            <CheckIcon v-if="i < idx" data-icon="inline-start" />
            {{ STATE_LABEL[s] }}
          </Badge>
        </li>
      </ol>
      <p v-if="pollError" class="text-sm text-muted-foreground" role="status">
        Live updates paused: {{ pollError }} Retrying.
      </p>
    </CardContent>
  </Card>
</template>
