<script setup lang="ts">
import type { HTMLAttributes } from 'vue'
import { computed } from 'vue'

import { cn } from '@utils/cn'
import { renderMarkdown } from '@utils/markdown'

/** Text someone wrote, or the AI drafted, shown as Markdown. `inline` is for one-line list items. */
const props = defineProps<{ source: string; inline?: boolean; class?: HTMLAttributes['class'] }>()
const html = computed(() => renderMarkdown(props.source, { inline: props.inline }))
// Take the surrounding text colour and size (typeset forces foreground and enlarges text 1.125× below 48rem), and tint
// code from that colour, so code reads on any surface (cards, tinted alerts, dark mode). A colour or size passed in
// `class` wins over the inherited one.
const classes = computed(() =>
  // Code directly under the root has no <p> around it in inline mode, so tint every code and clear it inside <pre>
  cn(
    'typeset text-[length:inherit] text-inherit [&_code]:bg-current/10 [&_pre]:bg-current/5 [&_pre_code]:bg-transparent',
    props.class,
  ),
)
</script>

<template>
  <!-- renderMarkdown sanitises its output, so v-html is safe here -->
  <span v-if="inline" :class="classes" v-html="html" />
  <div v-else :class="classes" v-html="html" />
</template>
