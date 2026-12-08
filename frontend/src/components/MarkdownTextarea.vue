<script setup lang="ts">
import { ref, watch } from 'vue'

import { Tabs, TabsContent, TabsList, TabsTrigger } from '@components/ui/tabs'
import { Textarea } from '@components/ui/textarea'

import MarkdownView from './MarkdownView.vue'

/** A Textarea with Write and Preview tabs. Attributes such as `id` and `aria-*` go to the textarea, so labels still find it. */
defineOptions({ inheritAttrs: false })
const model = defineModel<string>({ default: '' })
const tab = ref('write')
// Back to Write when the parent clears the text after sending it
watch(model, (v) => {
  if (!v) {
    tab.value = 'write'
  }
})
</script>

<template>
  <!-- The textarea stays mounted in Preview, so labels and focus by id still find it -->
  <Tabs v-model="tab" :unmount-on-hide="false">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <TabsList>
        <TabsTrigger value="write">Write</TabsTrigger>
        <TabsTrigger value="preview" data-test="preview-tab">Preview</TabsTrigger>
      </TabsList>
      <span class="text-xs text-muted-foreground">Markdown supported</span>
    </div>
    <!-- Not a Tab stop itself: the textarea inside already is -->
    <TabsContent value="write" tabindex="-1">
      <Textarea v-model="model" v-bind="$attrs" />
    </TabsContent>
    <TabsContent value="preview" class="min-h-16 rounded-md border px-2.5 py-2" data-test="preview">
      <!-- Rendered only while shown; hidden, it would re-render on every keystroke -->
      <MarkdownView v-if="tab === 'preview' && model.trim()" :source="model" />
      <p v-else class="text-muted-foreground">Nothing to preview.</p>
    </TabsContent>
  </Tabs>
</template>
