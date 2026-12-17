<script setup lang="ts">
import { CircleAlertIcon } from '@lucide/vue'

import { useHealth } from '@api/generated/handoff'
import { Button } from '@components/ui/button'
import { Tooltip, TooltipContent, TooltipTrigger } from '@components/ui/tooltip'

// Asks the backend's /health every 30 s. The page's own polling only covers the handoff it shows, and a list
// that has stopped updating says nothing about why.
const { isSuccess, isError, isFetching, refetch } = useHealth({ query: { refetchInterval: 30_000 } })
</script>

<template>
  <div role="status" data-test="server-status" class="flex items-center">
    <Button
      v-if="isError"
      size="xs"
      variant="outline"
      class="border-warning/30 bg-warning/10 text-warning"
      :disabled="isFetching"
      data-test="server-down"
      @click="refetch()"
    >
      <CircleAlertIcon data-icon="inline-start" aria-hidden="true" />
      Can’t reach the server. Retry
    </Button>
    <Tooltip v-else-if="isSuccess">
      <TooltipTrigger as-child>
        <span class="flex size-6 items-center justify-center" tabindex="0" data-test="server-up">
          <span class="size-2 rounded-full bg-success" aria-hidden="true"></span>
          <span class="sr-only">Server connected</span>
        </span>
      </TooltipTrigger>
      <TooltipContent>Server connected</TooltipContent>
    </Tooltip>
  </div>
</template>
