<script setup lang="ts">
import {
  ActivityIcon,
  CircleCheckIcon,
  ExternalLinkIcon,
  ListTodoIcon,
  OctagonAlertIcon,
  PencilIcon,
  ScaleIcon,
  TriangleAlertIcon,
} from '@lucide/vue'
import { computed } from 'vue'

import type { BriefVersion } from '@api/generated/handoff.schemas'
import { Alert, AlertDescription, AlertTitle } from '@components/ui/alert'
import { Badge } from '@components/ui/badge'
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from '@components/ui/card'
import { formatDateTime, formatRelative } from '@utils/date'
import { isHttpUrl } from '@utils/text'

import AiLabel from './AiLabel.vue'
import MarkdownView from './MarkdownView.vue'

/** `sender` is the sender as the viewer sees them: `you` or their `@username`. */
const props = defineProps<{ brief: BriefVersion; sender: string }>()
const unfetched = (g: string) => g.toLowerCase().startsWith('content not fetched')
// The sender gets AiLabel's own hint; the receiver only sees the brief once the sender has approved it.
const aiHint = computed(() =>
  props.sender === 'you'
    ? undefined
    : `Written by AI and may contain mistakes. ${props.sender} reviewed it before sharing it with you.`,
)
</script>

<template>
  <Card role="region" aria-labelledby="brief-h">
    <CardHeader>
      <CardTitle>
        <h2 id="brief-h" class="flex flex-wrap items-center gap-2 text-lg font-semibold">
          Handoff brief
          <AiLabel v-if="brief.source === 'ai'" :hint="aiHint" />
          <Badge v-else variant="outline">
            <PencilIcon data-icon="inline-start" />
            Edited by {{ sender }}
          </Badge>
        </h2>
      </CardTitle>
      <CardDescription>
        Version {{ brief.version }} ·
        <time :datetime="brief.created_at" :title="formatDateTime(brief.created_at)">
          {{ formatRelative(brief.created_at) }}
        </time>
      </CardDescription>
      <CardAction v-if="$slots.actions"><slot name="actions" /></CardAction>
    </CardHeader>
    <CardContent class="flex flex-col gap-6">
      <Alert
        v-if="brief.content.gaps.length"
        role="note"
        data-test="gaps"
        class="border-warning/30 bg-warning/10 text-warning"
      >
        <TriangleAlertIcon />
        <AlertTitle>
          {{ brief.content.gaps.length }} gap{{ brief.content.gaps.length === 1 ? '' : 's' }} flagged by the AI
        </AlertTitle>
        <AlertDescription class="text-foreground">
          <ul class="flex list-disc flex-col gap-1 pl-5">
            <li v-for="(g, i) in brief.content.gaps" :key="i" class="break-words">
              <strong v-if="unfetched(g)" class="font-medium">Link content could not be fetched.</strong>
              <MarkdownView :source="g" inline />
            </li>
          </ul>
        </AlertDescription>
      </Alert>
      <p v-else data-test="gaps" class="flex items-center gap-2 text-sm text-success">
        <CircleCheckIcon class="size-4" aria-hidden="true" />
        No gaps flagged by the AI.
      </p>

      <section class="flex flex-col gap-1.5">
        <h3 class="flex items-center gap-2 text-sm font-medium text-muted-foreground">
          <ActivityIcon class="size-4" aria-hidden="true" />
          Progress
        </h3>
        <!-- ml-1.75 centres each 2px rule under its 16px icon; pl-3.75 then lines the text up with the heading -->
        <MarkdownView :source="brief.content.progress" class="ml-1.75 border-l-2 pl-3.75" />
      </section>

      <section
        v-for="s in [
          { title: 'Decisions', icon: ScaleIcon, items: brief.content.decisions },
          { title: 'Remaining tasks', icon: ListTodoIcon, items: brief.content.remaining_tasks },
          { title: 'Blockers', icon: OctagonAlertIcon, items: brief.content.blockers },
        ]"
        :key="s.title"
        class="flex flex-col gap-1.5"
      >
        <h3 class="flex items-center gap-2 text-sm font-medium text-muted-foreground">
          <component :is="s.icon" class="size-4" aria-hidden="true" />
          {{ s.title }}
          <span v-if="s.items.length" class="tabular-nums">({{ s.items.length }})</span>
        </h3>
        <ul
          v-if="s.items.length"
          class="ml-1.75 flex list-disc flex-col gap-1 border-l-2 pl-8 leading-relaxed marker:text-primary"
        >
          <li v-for="(x, i) in s.items" :key="i"><MarkdownView :source="x" inline /></li>
        </ul>
        <p v-else class="ml-1.75 border-l-2 pl-3.75 text-sm text-muted-foreground">None.</p>
      </section>

      <section class="flex flex-col gap-1.5">
        <h3 class="flex items-center gap-2 text-sm font-medium text-muted-foreground">
          <ExternalLinkIcon class="size-4" aria-hidden="true" />
          References
        </h3>
        <ul v-if="brief.content.references.length" class="ml-1.75 flex flex-col gap-2 border-l-2 pl-3.75">
          <li v-for="r in brief.content.references" :key="r.url" class="flex flex-col">
            <!-- Only http(s) becomes a link: the sender can type any text here, including javascript: -->
            <a
              v-if="isHttpUrl(r.url)"
              :href="r.url"
              target="_blank"
              rel="noopener noreferrer"
              class="font-medium break-all text-primary underline-offset-4 hover:underline"
            >
              {{ r.title || r.url }}
              <span class="sr-only">(opens in a new tab)</span>
            </a>
            <span v-else class="font-medium break-all">{{ r.title || r.url }}</span>
            <MarkdownView v-if="r.note" :source="r.note" inline class="text-sm text-muted-foreground" />
          </li>
        </ul>
        <p v-else class="ml-1.75 border-l-2 pl-3.75 text-sm text-muted-foreground">None.</p>
      </section>
    </CardContent>
  </Card>
</template>
