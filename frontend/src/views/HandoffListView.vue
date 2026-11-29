<script setup lang="ts">
import { describeError } from '../api/client'
import { useListHandoffs } from '../api/generated/handoff'
import ErrorAlert from '../components/ErrorAlert.vue'
import { useSessionStore } from '../stores/session'
import { STATE_LABEL, fmtTime } from '../utils'

// Refetches on every mount, so a handoff created a moment ago is already listed.
const { data: items, error, isFetching, refetch } = useListHandoffs()
const session = useSessionStore()
</script>

<template>
  <h1>Handoffs</h1>
  <div class="row" style="margin-bottom: 1rem">
    <RouterLink v-if="session.role === 'sender'" to="/handoffs/new" data-test="new-link">
      Create a new handoff
    </RouterLink>
    <button type="button" :disabled="isFetching" @click="refetch()">Refresh</button>
  </div>
  <ErrorAlert :message="error ? describeError(error) : null">
    <button type="button" @click="refetch()">Retry</button>
  </ErrorAlert>
  <p v-if="isFetching" role="status">Loading...</p>
  <p v-else-if="!items?.length && !error" class="meta">No handoffs yet.</p>
  <ul style="list-style: none; padding: 0">
    <li v-for="h in items" :key="h.id" class="card">
      <RouterLink :to="`/handoffs/${h.id}`"><strong>{{ h.title }}</strong></RouterLink>
      <span class="badge" style="margin-left: 0.5rem">{{ STATE_LABEL[h.state] }}</span>
      <div class="meta">{{ h.question_count }} question(s), updated {{ fmtTime(h.updated_at) }}</div>
    </li>
  </ul>
</template>
