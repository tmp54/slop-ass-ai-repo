<script setup lang="ts">
import { ArrowRightLeftIcon, LogOutIcon } from '@lucide/vue'
import { useColorMode } from '@vueuse/core'
import { watch } from 'vue'
import { NavigationFailureType, isNavigationFailure, useRouter } from 'vue-router'

import { useLogout } from '@api/generated/handoff'
import ModeToggle from '@components/ModeToggle.vue'
import { Button } from '@components/ui/button'
import { Separator } from '@components/ui/separator'
import { Toaster } from '@components/ui/sonner'
import { TooltipProvider } from '@components/ui/tooltip'
import { useSessionStore } from '@stores/session'

import 'vue-sonner/style.css'

const session = useSessionStore()
const router = useRouter()
const mode = useColorMode()
const { mutateAsync: logout } = useLogout()

// A revoked token signs the user out from inside the API client; send them to the sign-in page.
watch(
  () => session.current,
  (now) => {
    if (!now) {
      void router.push('/')
    }
  },
)

async function signOut() {
  // Leave the page first, so its unsaved-changes guard can still cancel the sign-out.
  if (isNavigationFailure(await router.push('/handoffs'), NavigationFailureType.aborted)) {
    return
  }
  await logout().catch(() => undefined) // the token is dropped locally either way
  session.signOut()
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
          :to="session.current ? '/handoffs' : '/'"
          class="flex items-center gap-2 rounded-md font-heading text-lg font-semibold outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
        >
          <span class="flex size-7 items-center justify-center rounded-lg bg-primary text-primary-foreground">
            <ArrowRightLeftIcon class="size-4" aria-hidden="true" />
          </span>
          <span class="max-sm:sr-only">Handoff</span>
        </RouterLink>
        <span class="grow"></span>
        <div class="flex items-center gap-2">
          <template v-if="session.current">
            <span class="text-sm text-muted-foreground max-sm:sr-only" data-test="username">
              {{ session.current.username }}
            </span>
            <Button size="sm" variant="outline" data-test="sign-out" @click="signOut">
              <LogOutIcon data-icon="inline-start" />
              Sign out
            </Button>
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
