<script setup lang="ts">
import { ChevronRightIcon, InboxIcon, MessageCircleQuestionIcon, PlusIcon, RefreshCwIcon } from '@lucide/vue'
import { computed, ref } from 'vue'

import { describeError } from '@api/client'
import { useListHandoffs } from '@api/generated/handoff'
import type { HandoffSummary } from '@api/generated/handoff.schemas'
import ErrorAlert from '@components/ErrorAlert.vue'
import ErrorState from '@components/ErrorState.vue'
import StateBadge from '@components/StateBadge.vue'
import { Button } from '@components/ui/button'
import { ButtonGroup } from '@components/ui/button-group'
import { Empty, EmptyContent, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@components/ui/empty'
import { Item, ItemActions, ItemContent, ItemDescription, ItemTitle } from '@components/ui/item'
import { Skeleton } from '@components/ui/skeleton'
import { Tooltip, TooltipContent, TooltipTrigger } from '@components/ui/tooltip'
import { cn } from '@utils/cn'
import { formatDateTime, formatRelative } from '@utils/date'
import { listAction, lastStep, needsMyAction, STATE_ORDER } from '@utils/state'
import { handle } from '@utils/text'

// Refetches on every mount, so a handoff created a moment ago is already listed.
const { data: items, error, isPending, isFetching, refetch } = useListHandoffs()

type Filter = 'all' | 'mine' | 'open' | 'done'
const FILTERS: Array<{ key: Filter; label: string }> = [
  { key: 'all', label: 'All' },
  { key: 'mine', label: 'Waiting for me' },
  { key: 'open', label: 'In progress' },
  { key: 'done', label: 'Completed' },
]
// Which of the three groups each filter shows; "In progress" is everything not completed.
const SHOWN: Record<Filter, Array<string>> = {
  all: ['mine', 'waiting', 'done'],
  mine: ['mine'],
  open: ['mine', 'waiting'],
  done: ['done'],
}
const filter = ref<Filter>('all')

// Newest activity first inside each group.
const byRecent = (a: HandoffSummary, b: HandoffSummary) => b.updated_at.localeCompare(a.updated_at)
const allGroups = computed(() => {
  const all = [...(items.value ?? [])].sort(byRecent)
  return [
    { key: 'mine', title: 'Your turn', items: all.filter((h) => needsMyAction(h)) },
    {
      key: 'waiting',
      title: 'Waiting on the other side',
      items: all.filter((h) => h.state !== 'completed' && !needsMyAction(h)),
    },
    { key: 'done', title: 'Completed', items: all.filter((h) => h.state === 'completed') },
  ]
})
const groupSize = (key: string) => allGroups.value.find((g) => g.key === key)?.items.length ?? 0
const counts = computed(
  () =>
    Object.fromEntries(
      FILTERS.map((f) => [f.key, SHOWN[f.key].reduce((total, key) => total + groupSize(key), 0)]),
    ) as Record<Filter, number>,
)
const groups = computed(() => allGroups.value.filter((g) => SHOWN[filter.value].includes(g.key) && g.items.length))
</script>

<template>
  <div class="flex flex-col gap-8">
    <header class="flex flex-wrap items-end gap-4">
      <div class="flex min-w-0 grow flex-col gap-1">
        <h1 class="font-heading text-2xl font-semibold tracking-tight sm:text-3xl">Handoffs</h1>
        <p class="text-muted-foreground">
          Hand work over and review the AI brief, or pick work up by asking questions and restating the next steps.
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
        <Button as-child>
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
            Write up where your work stands and the AI turns it into a brief for the person taking over. Handoffs sent
            to you show up here too.
          </EmptyDescription>
        </EmptyHeader>
        <EmptyContent>
          <Button as-child>
            <RouterLink to="/handoffs/new">
              <PlusIcon data-icon="inline-start" />
              Create your first handoff
            </RouterLink>
          </Button>
          <Button variant="outline" :disabled="isFetching" @click="refetch()">
            <RefreshCwIcon data-icon="inline-start" />
            Check again
          </Button>
        </EmptyContent>
      </Empty>

      <ButtonGroup v-if="items?.length" role="group" aria-label="Filter handoffs" data-test="filters">
        <Button
          v-for="f in FILTERS"
          :key="f.key"
          :variant="filter === f.key ? 'default' : 'outline'"
          size="sm"
          :aria-pressed="filter === f.key"
          :data-test="`filter-${f.key}`"
          @click="filter = f.key"
        >
          {{ f.label }}
          <span class="tabular-nums opacity-70">{{ counts[f.key] }}</span>
        </Button>
      </ButtonGroup>

      <p v-if="items?.length && !groups.length" class="text-muted-foreground" data-test="no-match">
        Nothing matches this filter.
        <Button variant="link" class="h-auto p-0" @click="filter = 'all'">Show all handoffs</Button>
      </p>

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
                  <ItemDescription class="flex flex-wrap items-center gap-x-2 gap-y-1">
                    <span class="tabular-nums">#{{ h.id }}</span>
                    <span aria-hidden="true">·</span>
                    <span>{{ h.role === 'sender' ? `To ${handle(h.receiver)}` : `From ${handle(h.sender)}` }}</span>
                    <template v-if="h.question_count">
                      <span aria-hidden="true">·</span>
                      <span class="flex items-center gap-1">
                        <MessageCircleQuestionIcon class="size-3.5" aria-hidden="true" />
                        {{ h.question_count }} question{{ h.question_count === 1 ? '' : 's' }}
                        <span v-if="h.unanswered_count" class="font-medium text-warning" data-test="unanswered">
                          ({{ h.unanswered_count }} unanswered)
                        </span>
                      </span>
                    </template>
                    <span aria-hidden="true">·</span>
                    <span>
                      Updated
                      <time :datetime="h.updated_at" :title="formatDateTime(h.updated_at)">
                        {{ formatRelative(h.updated_at) }}
                      </time>
                    </span>
                  </ItemDescription>
                  <p v-if="listAction(h)" class="flex flex-wrap items-center gap-x-2 text-sm" data-test="next">
                    <span
                      :class="
                        listAction(h)?.tone === 'action'
                          ? 'font-medium text-primary'
                          : 'font-medium text-muted-foreground'
                      "
                    >
                      {{ listAction(h)?.text }}
                    </span>
                    <template v-if="lastStep(h)">
                      <span aria-hidden="true" class="text-muted-foreground">·</span>
                      <span class="text-muted-foreground" data-test="last-step">Last: {{ lastStep(h) }}</span>
                    </template>
                  </p>
                  <p v-else-if="lastStep(h)" class="text-sm text-muted-foreground" data-test="last-step">
                    Last: {{ lastStep(h) }}
                  </p>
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
