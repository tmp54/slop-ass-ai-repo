<script setup lang="ts">
import { InboxIcon, SendIcon, SparklesIcon } from '@lucide/vue'

import type { Transition } from '@api/generated/handoff.schemas'
import { Card, CardContent, CardHeader, CardTitle } from '@components/ui/card'
import { cn } from '@utils/cn'
import { formatDateTime, formatRelative } from '@utils/date'
import { ACTOR_LABEL, EVENT_LABEL } from '@utils/state'

defineProps<{ transitions: Array<Transition> }>()
const ICON = { sender: SendIcon, receiver: InboxIcon, ai: SparklesIcon }
</script>

<template>
  <Card size="sm" role="region" aria-labelledby="hist-h">
    <CardHeader>
      <CardTitle><h2 id="hist-h">History</h2></CardTitle>
    </CardHeader>
    <CardContent>
      <ol class="flex flex-col">
        <li v-for="(t, i) in transitions" :key="i" class="relative flex gap-3 pb-4 last:pb-0">
          <span
            v-if="i < transitions.length - 1"
            class="absolute top-7 bottom-0 left-3 w-px bg-border"
            aria-hidden="true"
          ></span>
          <span
            :class="
              cn(
                'flex size-6 shrink-0 items-center justify-center rounded-full bg-muted text-muted-foreground',
                t.actor === 'ai' && 'bg-ai/10 text-ai',
              )
            "
            aria-hidden="true"
          >
            <component :is="ICON[t.actor]" class="size-3" />
          </span>
          <div class="flex min-w-0 flex-col">
            <p class="text-sm">
              <span class="font-medium">{{ ACTOR_LABEL[t.actor] }}</span>
              {{ EVENT_LABEL[t.event] }}
            </p>
            <time :datetime="t.created_at" :title="formatDateTime(t.created_at)" class="text-xs text-muted-foreground">
              {{ formatRelative(t.created_at) }}
            </time>
          </div>
        </li>
      </ol>
    </CardContent>
  </Card>
</template>
