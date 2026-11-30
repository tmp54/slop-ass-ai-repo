<script setup lang="ts">
import { useRouter } from 'vue-router'

import { Badge } from '@components/ui/badge'
import { Button } from '@components/ui/button'
import { useSessionStore } from '@stores/session'

const session = useSessionStore()
const router = useRouter()
function switchRole() {
  session.clear()
  void router.push('/')
}
</script>

<template>
  <a
    class="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:rounded-md focus:bg-background focus:p-2"
    href="#main"
  >
    Skip to content
  </a>
  <header class="border-b bg-background">
    <div class="mx-auto flex max-w-4xl flex-wrap items-center gap-4 px-4 py-2">
      <RouterLink to="/handoffs" class="font-heading font-semibold">Developer Handoff Tool</RouterLink>
      <span class="grow"></span>
      <template v-if="session.role">
        <span class="flex items-center gap-2 text-sm text-muted-foreground">
          Acting as
          <Badge variant="secondary" data-test="role-badge">{{ session.role }}</Badge>
        </span>
        <Button variant="outline" size="sm" @click="switchRole">Switch role</Button>
      </template>
    </div>
  </header>
  <main id="main" tabindex="-1" class="mx-auto flex max-w-4xl flex-col gap-6 p-4 outline-none">
    <RouterView />
  </main>
</template>
