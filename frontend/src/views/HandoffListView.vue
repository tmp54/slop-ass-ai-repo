<script setup lang="ts">
import { PlusIcon, RefreshCwIcon } from '@lucide/vue'

import { describeError } from '@api/client'
import { useListHandoffs } from '@api/generated/handoff'
import ErrorAlert from '@components/ErrorAlert.vue'
import { Badge } from '@components/ui/badge'
import { Button } from '@components/ui/button'
import { Empty, EmptyDescription, EmptyHeader, EmptyTitle } from '@components/ui/empty'
import { Item, ItemActions, ItemContent, ItemDescription, ItemGroup, ItemTitle } from '@components/ui/item'
import { Spinner } from '@components/ui/spinner'
import { useSessionStore } from '@stores/session'
import { formatDateTime } from '@utils/date'
import { STATE_LABEL } from '@utils/state'

// Refetches on every mount, so a handoff created a moment ago is already listed.
const { data: items, error, isFetching, refetch } = useListHandoffs()
const session = useSessionStore()
</script>

<template>
  <div class="flex flex-wrap items-center gap-2">
    <h1 class="grow font-heading text-2xl font-semibold">Handoffs</h1>
    <Button variant="outline" :disabled="isFetching" @click="refetch()">
      <Spinner v-if="isFetching" data-icon="inline-start" />
      <RefreshCwIcon v-else data-icon="inline-start" />
      Refresh
    </Button>
    <Button v-if="session.role === 'sender'" as-child>
      <RouterLink to="/handoffs/new" data-test="new-link">
        <PlusIcon data-icon="inline-start" />
        Create a new handoff
      </RouterLink>
    </Button>
  </div>
  <ErrorAlert :message="error ? describeError(error) : null">
    <Button variant="outline" size="sm" @click="refetch()">Retry</Button>
  </ErrorAlert>
  <Empty v-if="!isFetching && !items?.length && !error" class="border">
    <EmptyHeader>
      <EmptyTitle>No handoffs yet</EmptyTitle>
      <EmptyDescription v-if="session.role === 'sender'">Create one to hand your work over.</EmptyDescription>
    </EmptyHeader>
  </Empty>
  <ItemGroup>
    <Item v-for="h in items" :key="h.id" variant="outline" role="listitem" as-child>
      <RouterLink :to="`/handoffs/${h.id}`">
        <ItemContent>
          <ItemTitle>{{ h.title }}</ItemTitle>
          <ItemDescription>
            {{ h.question_count }} question(s), updated {{ formatDateTime(h.updated_at) }}
          </ItemDescription>
        </ItemContent>
        <ItemActions>
          <Badge variant="secondary">{{ STATE_LABEL[h.state] }}</Badge>
        </ItemActions>
      </RouterLink>
    </Item>
  </ItemGroup>
</template>
