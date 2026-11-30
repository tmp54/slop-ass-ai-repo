<script setup lang="ts">
import { CircleAlertIcon } from '@lucide/vue'

import { Alert, AlertDescription } from '@components/ui/alert'

defineProps<{ message: string | null }>()
</script>

<template>
  <Alert v-if="message" variant="destructive" data-test="error">
    <CircleAlertIcon />
    <AlertDescription class="flex flex-col items-start gap-2">
      <p>{{ message }}</p>
      <slot />
    </AlertDescription>
  </Alert>
</template>
