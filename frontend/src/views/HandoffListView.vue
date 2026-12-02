<script setup lang="ts">
import { ChevronRightIcon, InboxIcon, MessageCircleQuestionIcon, PlusIcon, RefreshCwIcon } from '@lucide/vue'
import { computed } from 'vue'

import { describeError } from '@api/client'
import { useListHandoffs } from '@api/generated/handoff'
import type { HandoffSummary } from '@api/generated/handoff.schemas'
import ErrorAlert from '@components/ErrorAlert.vue'
import ErrorState from '@components/ErrorState.vue'
import StateBadge from '@components/StateBadge.vue'
import { Button } from '@components/ui/button'
import { Empty, EmptyContent, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@components/ui/empty'
import { Item, ItemActions, ItemContent, ItemDescription, ItemTitle } from '@components/ui/item'
import { Skeleton } from '@components/ui/skeleton'
import { Tooltip, TooltipContent, TooltipTrigger } from '@components/ui/tooltip'
import { useSessionStore } from '@stores/session'
import { cn } from '@utils/cn'
import { formatDateTime, formatRelative } from '@utils/date'
import { STATE_ORDER, TURN } from '@utils/state'

// Refetches on every mount, so a handoff created a moment ago is already listed.
const { data: items, error, isPending, isFetching, refetch } = useListHandoffs()
const session = useSessionStore()

const mine = (h: HandoffSummary) => TURN[h.state] === session.role
const groups = computed(() => {
  const all = items.value ?? []
  return [
    { key: 'mine', title: 'Your turn', items: all.filter(mine) },
    { key: 'waiting', title: 'Waiting on the other side', items: all.filter((h) => TURN[h.state] && !mine(h)) },
    { key: 'done', title: 'Completed', items: all.filter((h) => h.state === 'completed') },
  ].filter((g) => g.items.length)
})
</script>

<template>
  <div class="flex flex-col gap-8">
    <header class="flex flex-wrap items-end gap-4">
      <div class="flex min-w-0 grow flex-col gap-1">
        <h1 class="font-heading text-2xl font-semibold tracking-tight sm:text-3xl">Handoffs</h1>
        <p class="text-muted-foreground">
          {{
            session.role === 'sender'
              ? 'Hand work over, review the AI brief and confirm the receiver understood it.'
              : 'Pick up work: read the brief, ask questions and restate the next steps.'
          }}
        </p>
      </div>
      <div class="flex gap-2">
        <Tooltip>
          <TooltipTrigger as-child>
            <Button variant="outline" size="icon" aria-label="Refresh list" :disabled="isFetching" @click="refetch()">
              <RefreshCwIcon :class="isFetching && 'motion-safe:animate-spin'" />
            </Button>
          </TooltipTrigger>
          <TooltipContent>Refresh</TooltipContent>
        </Tooltip>
        <Button v-if="session.role === 'sender'" as-child>
          <RouterLink to="/handoffs/new" data-test="new-link">
            <PlusIcon data-icon="inline-start" />
            New handoff
          </RouterLink>
        </Button>
      </div>
    </header>

    <ul v-if="isPending" class="flex flex-col gap-3" aria-busy="true" aria-label="Loading handoffs">
      <li v-for="i in 3" :key="i" class="flex items-center gap-4 rounded-xl border bg-card p-4">
        <div class="flex grow flex-col gap-2">
          <Skeleton class="h-5 w-1/2" />
          <Skeleton class="h-4 w-1/3" />
        </div>
        <Skeleton class="h-5 w-24 rounded-full" />
      </li>
    </ul>

    <ErrorState v-else-if="error && !items" :error="error" what="handoffs" :retrying="isFetching" @retry="refetch()" />

    <template v-else>
      <ErrorAlert
        v-if="error"
        :message="`Showing the list from before. ${describeError(error)}`"
        title="Couldn’t refresh the list"
      >
        <Button variant="outline" size="sm" :disabled="isFetching" @click="refetch()">Try again</Button>
      </ErrorAlert>

      <Empty v-if="!items?.length" class="border border-dashed bg-card" data-test="empty">
        <EmptyHeader>
          <EmptyMedia variant="icon" class="bg-accent text-primary"><InboxIcon /></EmptyMedia>
          <EmptyTitle>No handoffs yet</EmptyTitle>
          <EmptyDescription>
            {{
              session.role === 'sender'
                ? 'Write up where your work stands and the AI turns it into a brief for the person taking over.'
                : 'When a sender hands work over to you, it shows up here.'
            }}
          </EmptyDescription>
        </EmptyHeader>
        <EmptyContent>
          <Button v-if="session.role === 'sender'" as-child>
            <RouterLink to="/handoffs/new">
              <PlusIcon data-icon="inline-start" />
              Create your first handoff
            </RouterLink>
          </Button>
          <Button v-else variant="outline" :disabled="isFetching" @click="refetch()">
            <RefreshCwIcon data-icon="inline-start" />
            Check again
          </Button>
        </EmptyContent>
      </Empty>

      <section v-for="g in groups" :key="g.key" :aria-labelledby="`g-${g.key}`" class="flex flex-col gap-3">
        <h2 :id="`g-${g.key}`" class="flex items-center gap-2 text-sm font-medium text-muted-foreground">
          <span v-if="g.key === 'mine'" class="size-2 rounded-full bg-primary" aria-hidden="true"></span>
          {{ g.title }}
          <span class="tabular-nums">({{ g.items.length }})</span>
        </h2>
        <ul class="flex flex-col gap-2">
          <li v-for="h in g.items" :key="h.id">
            <Item
              variant="outline"
              as-child
              :class="cn('group bg-card shadow-xs hover:border-primary/40', g.key === 'done' && 'opacity-80')"
            >
              <RouterLink :to="`/handoffs/${h.id}`">
                <ItemContent class="min-w-0">
                  <ItemTitle class="text-base font-semibold">{{ h.title }}</ItemTitle>
                  <ItemDescription class="flex flex-wrap items-center gap-x-3 gap-y-1">
                    <span class="tabular-nums">#{{ h.id }}</span>
                    <span v-if="h.question_count" class="flex items-center gap-1">
                      <MessageCircleQuestionIcon class="size-3.5" aria-hidden="true" />
                      {{ h.question_count }} question{{ h.question_count === 1 ? '' : 's' }}
                    </span>
                    <span>
                      Updated
                      <time :datetime="h.updated_at" :title="formatDateTime(h.updated_at)">
                        {{ formatRelative(h.updated_at) }}
                      </time>
                    </span>
                  </ItemDescription>
                </ItemContent>
                <ItemActions class="flex-col items-end gap-2">
                  <StateBadge :state="h.state" />
                  <span
                    v-if="h.state !== 'completed'"
                    class="hidden gap-0.5 sm:flex"
                    :aria-label="`Step ${STATE_ORDER.indexOf(h.state) + 1} of ${STATE_ORDER.length}`"
                    role="img"
                  >
                    <span
                      v-for="(s, i) in STATE_ORDER"
                      :key="s"
                      :class="cn('h-1 w-3 rounded-full bg-border', i <= STATE_ORDER.indexOf(h.state) && 'bg-primary')"
                    ></span>
                  </span>
                </ItemActions>
                <ChevronRightIcon
                  class="size-4 shrink-0 text-muted-foreground transition-transform group-hover:translate-x-0.5"
                  aria-hidden="true"
                />
              </RouterLink>
            </Item>
          </li>
        </ul>
      </section>
    </template>
  </div>
</template>
