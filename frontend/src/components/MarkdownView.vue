<script setup lang="ts">
import { computed } from 'vue'

import { renderMarkdown } from '@utils/markdown'

/** Text someone wrote, or the AI drafted, shown as Markdown. `inline` is for one-line list items. */
const props = defineProps<{ source: string; inline?: boolean }>()
const html = computed(() => renderMarkdown(props.source, { inline: props.inline }))
</script>

<template>
  <!-- renderMarkdown sanitises its output, so v-html is safe here -->
  <span v-if="inline" class="typeset" v-html="html" />
  <div v-else class="typeset" v-html="html" />
</template>
