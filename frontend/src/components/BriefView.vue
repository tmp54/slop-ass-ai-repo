<script setup lang="ts">
import { TriangleAlertIcon } from '@lucide/vue'

import type { BriefVersion } from '@api/generated/handoff.schemas'
import { Alert, AlertDescription, AlertTitle } from '@components/ui/alert'
import { Badge } from '@components/ui/badge'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@components/ui/card'
import { formatDateTime } from '@utils/date'

import AiLabel from './AiLabel.vue'

defineProps<{ brief: BriefVersion }>()
const unfetched = (g: string) => g.toLowerCase().startsWith('content not fetched')
</script>

<template>
  <Card role="region" aria-labelledby="brief-h">
    <CardHeader>
      <CardTitle>
        <h2 id="brief-h" class="flex flex-wrap items-center gap-2">
          Handoff brief
          <AiLabel v-if="brief.source === 'ai'" />
          <Badge v-else variant="outline">Edited by sender</Badge>
        </h2>
      </CardTitle>
      <CardDescription>Version {{ brief.version }}, {{ formatDateTime(brief.created_at) }}</CardDescription>
    </CardHeader>
    <CardContent class="flex flex-col gap-4">
      <div class="flex flex-col gap-1">
        <h3 class="font-medium">Progress</h3>
        <p class="whitespace-pre-wrap">{{ brief.content.progress }}</p>
      </div>
      <div
        v-for="[title, items] in [
          ['Decisions', brief.content.decisions],
          ['Remaining tasks', brief.content.remaining_tasks],
          ['Blockers', brief.content.blockers],
        ] as const"
        :key="title"
        class="flex flex-col gap-1"
      >
        <h3 class="font-medium">{{ title }}</h3>
        <ul v-if="items.length" class="list-disc pl-5">
          <li v-for="(x, i) in items" :key="i">{{ x }}</li>
        </ul>
        <p v-else class="text-muted-foreground">None.</p>
      </div>
      <div class="flex flex-col gap-1">
        <h3 class="font-medium">References</h3>
        <ul v-if="brief.content.references.length" class="list-disc pl-5">
          <li v-for="r in brief.content.references" :key="r.url">
            <a :href="r.url" target="_blank" rel="noopener noreferrer" class="underline underline-offset-4">
              {{ r.title || r.url }}
            </a>
            <span v-if="r.note" class="text-muted-foreground">{{ ' - ' + r.note }}</span>
          </li>
        </ul>
        <p v-else class="text-muted-foreground">None.</p>
      </div>
      <Alert data-test="gaps" role="note">
        <TriangleAlertIcon />
        <AlertTitle>Gaps flagged by the AI</AlertTitle>
        <AlertDescription>
          <ul v-if="brief.content.gaps.length" class="list-disc pl-5">
            <li v-for="(g, i) in brief.content.gaps" :key="i" :class="{ 'font-medium text-foreground': unfetched(g) }">
              <span v-if="unfetched(g)">Link content could not be fetched.</span>
              {{ g }}
            </li>
          </ul>
          <p v-else>No gaps flagged.</p>
        </AlertDescription>
      </Alert>
    </CardContent>
  </Card>
</template>
