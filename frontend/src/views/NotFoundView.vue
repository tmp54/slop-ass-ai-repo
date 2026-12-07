<script setup lang="ts">
import { ArrowLeftIcon, CompassIcon } from '@lucide/vue'

import { Button } from '@components/ui/button'
import { Empty, EmptyContent, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@components/ui/empty'
import { useSessionStore } from '@stores/session'

const session = useSessionStore()
</script>

<template>
  <Empty class="rounded-xl border bg-card" data-test="not-found">
    <EmptyHeader>
      <EmptyMedia variant="icon"><CompassIcon /></EmptyMedia>
      <EmptyTitle>Page not found</EmptyTitle>
      <EmptyDescription>The page you’re looking for doesn’t exist. Check the address, or start over.</EmptyDescription>
    </EmptyHeader>
    <EmptyContent>
      <Button as-child>
        <RouterLink :to="session.current ? '/handoffs' : '/'">
          <ArrowLeftIcon data-icon="inline-start" />
          {{ session.current ? 'Go to handoffs' : 'Go to start' }}
        </RouterLink>
      </Button>
    </EmptyContent>
  </Empty>
</template>
