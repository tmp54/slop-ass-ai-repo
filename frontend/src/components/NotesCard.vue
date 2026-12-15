<script setup lang="ts">
import { ExternalLinkIcon } from '@lucide/vue'
import { computed, ref } from 'vue'

import { Button } from '@components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@components/ui/card'
import { cn } from '@utils/cn'

import MarkdownView from './MarkdownView.vue'

/** `sender` is the sender as the viewer sees them: `you` or their `@username`. */
const props = defineProps<{ notes: string; links: Array<string>; sender: string }>()
const expanded = ref(false)
const long = computed(() => props.notes.length > 400 || props.notes.split('\n').length > 8)
</script>

<template>
  <Card size="sm" role="region" aria-labelledby="notes-h">
    <CardHeader>
      <CardTitle>
        <h2 id="notes-h">{{ sender === 'you' ? 'Your notes' : `${sender}’s notes` }}</h2>
      </CardTitle>
      <CardDescription>What the AI drafted the brief from.</CardDescription>
    </CardHeader>
    <CardContent class="flex flex-col gap-3">
      <div class="flex flex-col items-start gap-1">
        <MarkdownView id="notes-text" :source="notes" :class="cn('text-sm', long && !expanded && 'line-clamp-8')" />
        <Button
          v-if="long"
          variant="link"
          size="sm"
          class="h-auto px-0"
          aria-controls="notes-text"
          :aria-expanded="expanded"
          @click="expanded = !expanded"
        >
          {{ expanded ? 'Show less' : 'Show all' }}
        </Button>
      </div>
      <ul v-if="links.length" class="flex flex-col gap-1 border-t pt-3" aria-label="Links">
        <li v-for="l in links" :key="l">
          <a
            :href="l"
            target="_blank"
            rel="noopener noreferrer"
            class="flex items-start gap-1.5 text-sm break-all text-primary underline-offset-4 hover:underline"
          >
            <ExternalLinkIcon class="mt-[3px] size-3.5 shrink-0" aria-hidden="true" />
            {{ l.replace(/^https?:\/\/(www\.)?/, '') }}
            <span class="sr-only">(opens in a new tab)</span>
          </a>
        </li>
      </ul>
    </CardContent>
  </Card>
</template>
