<script setup lang="ts">
import type { Transition } from '@api/generated/handoff.schemas'
import { Card, CardContent, CardHeader, CardTitle } from '@components/ui/card'
import { formatDateTime } from '@utils/date'
defineProps<{ transitions: Array<Transition> }>()
</script>

<template>
  <Card role="region" aria-labelledby="hist-h">
    <CardHeader>
      <CardTitle><h2 id="hist-h">History</h2></CardTitle>
    </CardHeader>
    <CardContent>
      <ol class="flex list-decimal flex-col gap-1 pl-5">
        <li v-for="(t, i) in transitions" :key="i">
          {{ t.event }} by {{ t.actor }} ({{ t.from_state ?? 'start' }} to {{ t.to_state }})
          <span class="text-muted-foreground">{{ formatDateTime(t.created_at) }}</span>
        </li>
      </ol>
    </CardContent>
  </Card>
</template>
