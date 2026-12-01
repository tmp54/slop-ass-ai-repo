<script setup lang="ts">
import { ArrowLeftIcon, CircleAlertIcon, FileQuestionIcon, RefreshCwIcon, WifiOffIcon } from '@lucide/vue'
import { computed } from 'vue'

import { ApiError, describeError } from '@api/client'
import { Button } from '@components/ui/button'
import { Empty, EmptyContent, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@components/ui/empty'
import { Spinner } from '@components/ui/spinner'

const props = defineProps<{ error: unknown; what: string; retrying?: boolean }>()
defineEmits<{ retry: [] }>()

const code = computed(() => (props.error instanceof ApiError ? props.error.code : null))
const view = computed(() => {
  if (code.value === 'network_error') {
    return {
      icon: WifiOffIcon,
      title: 'Can’t reach the server',
      text: 'Check that the backend is running, then try again.',
    }
  }
  if (code.value === 'not_found') {
    return {
      icon: FileQuestionIcon,
      title: `This ${props.what} doesn’t exist`,
      text: 'It may have been removed, or the link is wrong.',
    }
  }
  return { icon: CircleAlertIcon, title: `Couldn’t load the ${props.what}`, text: describeError(props.error) }
})
</script>

<template>
  <Empty class="rounded-xl border bg-card" role="alert" data-test="error-state">
    <EmptyHeader>
      <EmptyMedia variant="icon" class="bg-destructive/10 text-destructive">
        <component :is="view.icon" />
      </EmptyMedia>
      <EmptyTitle>{{ view.title }}</EmptyTitle>
      <EmptyDescription>{{ view.text }}</EmptyDescription>
    </EmptyHeader>
    <EmptyContent class="flex-row justify-center">
      <Button v-if="code === 'not_found'" variant="outline" as-child>
        <RouterLink to="/handoffs">
          <ArrowLeftIcon data-icon="inline-start" />
          Back to handoffs
        </RouterLink>
      </Button>
      <Button v-else :disabled="retrying" data-test="retry" @click="$emit('retry')">
        <Spinner v-if="retrying" data-icon="inline-start" />
        <RefreshCwIcon v-else data-icon="inline-start" />
        Try again
      </Button>
    </EmptyContent>
  </Empty>
</template>
