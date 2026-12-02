<script setup lang="ts">
import { ArrowRightLeftIcon, InboxIcon, SendIcon } from '@lucide/vue'
import { useColorMode } from '@vueuse/core'
import { useRoute, useRouter } from 'vue-router'
import { toast } from 'vue-sonner'

import ModeToggle from '@components/ModeToggle.vue'
import { Button } from '@components/ui/button'
import { ButtonGroup } from '@components/ui/button-group'
import { Separator } from '@components/ui/separator'
import { Toaster } from '@components/ui/sonner'
import { TooltipProvider } from '@components/ui/tooltip'
import { useSessionStore } from '@stores/session'
import type { Role } from '@stores/session'

import 'vue-sonner/style.css'

const session = useSessionStore()
const route = useRoute()
const router = useRouter()
const mode = useColorMode()

const ROLES = [
  { role: 'sender', label: 'Sender', icon: SendIcon },
  { role: 'receiver', label: 'Receiver', icon: InboxIcon },
] as const

async function switchRole(r: Role) {
  if (r === session.role) {
    return
  }
  // Leave a page the new role can't use first, so its unsaved-changes guard can still cancel the switch.
  if (route.meta.role && route.meta.role !== r && (await router.push('/handoffs'))) {
    return
  }
  session.setRole(r)
  toast.info(`You’re now the ${r}`, { description: 'Actions and visibility follow the new role.' })
}
</script>

<template>
  <TooltipProvider :delay-duration="300">
    <a
      class="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:rounded-md focus:bg-background focus:p-2 focus:ring-3 focus:ring-ring/50"
      href="#main"
    >
      Skip to content
    </a>
    <header class="sticky top-0 z-40 border-b bg-background/85 backdrop-blur-md">
      <div class="mx-auto flex h-14 max-w-6xl items-center gap-4 px-4 sm:px-6">
        <RouterLink
          :to="session.role ? '/handoffs' : '/'"
          class="flex items-center gap-2 rounded-md font-heading text-lg font-semibold outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
        >
          <span class="flex size-7 items-center justify-center rounded-lg bg-primary text-primary-foreground">
            <ArrowRightLeftIcon class="size-4" aria-hidden="true" />
          </span>
          <span class="max-sm:sr-only">Handoff</span>
        </RouterLink>
        <span class="grow"></span>
        <div class="flex items-center gap-2">
          <template v-if="session.role">
            <span id="role-label" class="text-sm text-muted-foreground max-sm:sr-only">Viewing as</span>
            <ButtonGroup aria-labelledby="role-label" data-test="role-switch">
              <Button
                v-for="r in ROLES"
                :key="r.role"
                size="sm"
                :variant="session.role === r.role ? 'default' : 'outline'"
                :aria-pressed="session.role === r.role"
                @click="switchRole(r.role)"
              >
                <component :is="r.icon" data-icon="inline-start" />
                {{ r.label }}
              </Button>
            </ButtonGroup>
            <Separator orientation="vertical" class="mx-1" />
          </template>
          <ModeToggle />
        </div>
      </div>
    </header>
    <main id="main" tabindex="-1" class="mx-auto w-full max-w-6xl px-4 py-8 outline-none sm:px-6">
      <RouterView />
    </main>
    <Toaster
      :theme="mode === 'dark' ? 'dark' : 'light'"
      close-button
      :toast-options="{
        classes: {
          toast: 'rounded-xl',
          success: '[&_[data-icon]]:text-success',
          error: '[&_[data-icon]]:text-destructive',
          warning: '[&_[data-icon]]:text-warning',
          info: '[&_[data-icon]]:text-primary',
        },
      }"
    />
  </TooltipProvider>
</template>
