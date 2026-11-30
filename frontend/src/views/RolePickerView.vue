<script setup lang="ts">
import { useRouter } from 'vue-router'

import { Button } from '@components/ui/button'
import { Card, CardDescription, CardFooter, CardHeader, CardTitle } from '@components/ui/card'
import { useSessionStore } from '@stores/session'
import type { Role } from '@stores/session'

const session = useSessionStore()
const router = useRouter()
function pick(r: Role) {
  session.setRole(r)
  void router.push('/handoffs')
}
</script>

<template>
  <Card>
    <CardHeader>
      <CardTitle><h1 class="text-2xl font-semibold">Who are you in this handoff?</h1></CardTitle>
      <CardDescription>
        There is no login in this prototype. Your choice decides which actions are offered.
      </CardDescription>
    </CardHeader>
    <CardFooter class="flex-wrap gap-2" role="group" aria-label="Choose your role">
      <Button data-test="pick-sender" @click="pick('sender')">I am the sender</Button>
      <Button data-test="pick-receiver" @click="pick('receiver')">I am the receiver</Button>
    </CardFooter>
  </Card>
</template>
