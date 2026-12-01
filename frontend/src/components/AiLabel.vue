<script setup lang="ts">
import { SparklesIcon } from '@lucide/vue'

import { Badge } from '@components/ui/badge'
import { Tooltip, TooltipContent, TooltipTrigger } from '@components/ui/tooltip'

withDefaults(defineProps<{ text?: string; hint?: string }>(), {
  text: 'AI-generated',
  hint: 'Written by AI and may contain mistakes. The sender reviews and edits it.',
})
</script>

<template>
  <Tooltip>
    <TooltipTrigger as-child>
      <Badge class="cursor-help bg-ai/10 font-medium text-ai" tabindex="0">
        <SparklesIcon data-icon="inline-start" />
        {{ text }}
      </Badge>
    </TooltipTrigger>
    <TooltipContent>{{ hint }}</TooltipContent>
  </Tooltip>
</template>
