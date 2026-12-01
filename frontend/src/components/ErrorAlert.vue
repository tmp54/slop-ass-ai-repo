<script setup lang="ts">
import { CircleAlertIcon, XIcon } from '@lucide/vue'

import { Alert, AlertAction, AlertDescription, AlertTitle } from '@components/ui/alert'
import { Button } from '@components/ui/button'

// Declaring onDismiss as a prop shows the close button only when the parent listens to @dismiss.
defineProps<{ message: string | null; title?: string; onDismiss?: () => void }>()
</script>

<template>
  <Alert
    v-if="message"
    variant="destructive"
    role="alert"
    data-test="error"
    class="border-destructive/30 bg-destructive/5 motion-safe:animate-in motion-safe:fade-in-0"
  >
    <CircleAlertIcon />
    <AlertTitle v-if="title">{{ title }}</AlertTitle>
    <AlertDescription class="flex flex-col items-start gap-2">
      <p>{{ message }}</p>
      <slot />
    </AlertDescription>
    <AlertAction v-if="onDismiss">
      <Button variant="ghost" size="icon-sm" aria-label="Dismiss error" @click="onDismiss">
        <XIcon />
      </Button>
    </AlertAction>
  </Alert>
</template>
