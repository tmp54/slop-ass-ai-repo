<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

import { describeError } from '@api/client'
import { useLogin, useRegister } from '@api/generated/handoff'
import ErrorAlert from '@components/ErrorAlert.vue'
import { Alert, AlertDescription } from '@components/ui/alert'
import { Button } from '@components/ui/button'
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@components/ui/card'
import { Field, FieldGroup, FieldLabel } from '@components/ui/field'
import { Input } from '@components/ui/input'
import { Spinner } from '@components/ui/spinner'
import { useSessionStore } from '@stores/session'

const session = useSessionStore()
const router = useRouter()
const mode = ref<'login' | 'register'>('login')
const username = ref('')
const password = ref('')

const login = useLogin()
const register = useRegister()
const active = computed(() => (mode.value === 'login' ? login : register))
const busy = computed(() => active.value.isPending.value)
const error = computed(() => active.value.error.value)

function switchMode() {
  mode.value = mode.value === 'login' ? 'register' : 'login'
  login.reset()
  register.reset()
}

async function submit() {
  const data = { username: username.value.trim(), password: password.value }
  // A failure shows through `error`.
  const s = await active.value.mutateAsync({ data }).catch(() => undefined)
  if (s) {
    session.signIn(s)
    await router.push('/handoffs')
  }
}
</script>

<template>
  <div class="mx-auto flex max-w-md flex-col gap-6 py-4 sm:py-10">
    <header class="flex flex-col gap-2 text-center">
      <h1 class="font-heading text-3xl font-semibold tracking-tight">
        {{ mode === 'login' ? 'Sign in' : 'Create an account' }}
      </h1>
      <p class="text-muted-foreground">Hand work over without losing the context.</p>
    </header>
    <form :aria-busy="busy" @submit.prevent="submit">
      <Card>
        <CardHeader>
          <CardTitle>{{ mode === 'login' ? 'Welcome back' : 'Pick a username and password' }}</CardTitle>
          <CardDescription v-if="mode === 'register'">
            3–32 letters, digits, “_” or “-”. The password needs at least 8 characters.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <fieldset :disabled="busy" class="contents">
            <FieldGroup>
              <Field>
                <FieldLabel for="username">Username</FieldLabel>
                <Input id="username" v-model="username" autocomplete="username" required />
              </Field>
              <Field>
                <FieldLabel for="password">Password</FieldLabel>
                <Input
                  id="password"
                  v-model="password"
                  type="password"
                  :autocomplete="mode === 'login' ? 'current-password' : 'new-password'"
                  required
                />
              </Field>
              <ErrorAlert
                :message="error ? describeError(error) : null"
                :title="mode === 'login' ? 'Could not sign in' : 'Could not register'"
              />
            </FieldGroup>
          </fieldset>
        </CardContent>
        <CardFooter class="flex-col items-stretch gap-3">
          <Button type="submit" :disabled="busy" data-test="submit">
            <Spinner v-if="busy" data-icon="inline-start" />
            {{ mode === 'login' ? 'Sign in' : 'Create account' }}
          </Button>
          <Button type="button" variant="link" data-test="switch-mode" :disabled="busy" @click="switchMode">
            {{ mode === 'login' ? 'No account yet? Register' : 'Already registered? Sign in' }}
          </Button>
        </CardFooter>
      </Card>
    </form>
    <Alert class="border-warning/30 bg-warning/5">
      <AlertDescription>
        Prototype sign-in only: passwords are hashed, but sessions never expire and there is no password reset or rate
        limiting. Don’t reuse a real password.
      </AlertDescription>
    </Alert>
  </div>
</template>
