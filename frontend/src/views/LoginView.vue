<script setup lang="ts">
import {
  CheckCircle2Icon,
  EyeIcon,
  EyeOffIcon,
  FileTextIcon,
  InboxIcon,
  MessagesSquareIcon,
  SendIcon,
  SparklesIcon,
  TriangleAlertIcon,
} from '@lucide/vue'
import { computed, nextTick, ref } from 'vue'
import { useRouter } from 'vue-router'

import { describeError, fieldErrors } from '@api/client'
import { useLogin, useRegister } from '@api/generated/handoff'
import ErrorAlert from '@components/ErrorAlert.vue'
import { Alert, AlertDescription, AlertTitle } from '@components/ui/alert'
import { Badge } from '@components/ui/badge'
import { Button } from '@components/ui/button'
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@components/ui/card'
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel } from '@components/ui/field'
import { Input } from '@components/ui/input'
import { InputGroup, InputGroupAddon, InputGroupButton, InputGroupInput } from '@components/ui/input-group'
import { Spinner } from '@components/ui/spinner'
import { useSessionStore } from '@stores/session'

type FieldName = 'username' | 'password'
const FIELDS: ReadonlyArray<FieldName> = ['username', 'password']
const USERNAME = /^[A-Za-z0-9_-]{3,32}$/

const session = useSessionStore()
const router = useRouter()
const mode = ref<'login' | 'register'>('login')
const username = ref('')
const password = ref('')
const showPassword = ref(false)
const submitted = ref(false)

const login = useLogin()
const register = useRegister()
const active = computed(() => (mode.value === 'login' ? login : register))
const busy = computed(() => active.value.isPending.value)
const error = computed(() => active.value.error.value)

// Registering checks the backend's `Username` and `Password` rules with the same messages (schemas.py). Signing in
// only needs both fields: the backend answers every failed sign-in alike, so the form gives no hints either.
const errors = computed(() => {
  const e: Partial<Record<FieldName, string>> = {}
  const registering = mode.value === 'register'
  const name = username.value.trim()
  if (!name) {
    e.username = 'Enter a username.'
  } else if (registering && !USERNAME.test(name)) {
    e.username = 'Use 3–32 letters, digits, “_” or “-”.'
  }
  if (!password.value) {
    e.password = 'Enter a password.'
  } else if (registering && password.value.length < 8) {
    e.password = 'Use at least 8 characters.'
  } else if (registering && password.value.length > 128) {
    e.password = 'Use at most 128 characters.'
  }
  return e
})

/** Rule checks the form missed. Only registering returns them; every other failure is generic and goes in the alert. */
const serverErrors = computed(() => {
  const byField = fieldErrors(error.value)
  const e: Partial<Record<FieldName, string>> = {}
  for (const f of FIELDS) {
    if (byField[f]) {
      e[f] = byField[f]
    }
  }
  return e
})
const shown = computed(() => ({ ...serverErrors.value, ...(submitted.value ? errors.value : {}) }))
// Errors shown on a field are not repeated in the alert.
const formError = computed(() =>
  error.value && Object.keys(serverErrors.value).length === 0 ? describeError(error.value) : null,
)

function switchMode() {
  mode.value = mode.value === 'login' ? 'register' : 'login'
  submitted.value = false
  login.reset()
  register.reset()
}

async function focusField(field: FieldName) {
  await nextTick() // the fieldset is still disabled until the pending state renders away
  const el = document.getElementById(field)
  el?.focus()
  if (el instanceof HTMLInputElement) {
    el.select()
  }
}

async function submit() {
  submitted.value = true
  const invalid = FIELDS.find((f) => errors.value[f])
  if (invalid) {
    await focusField(invalid)
    return
  }
  const data = { username: username.value.trim(), password: password.value }
  // A failure shows through `error`.
  const s = await active.value.mutateAsync({ data }).catch(() => undefined)
  if (s) {
    session.signIn(s)
    await router.push('/handoffs')
    return
  }
  // Only a rule check points at a field. A generic failure says nothing about which field is wrong, so focus stays.
  const field = FIELDS.find((f) => serverErrors.value[f])
  if (field) {
    await focusField(field)
  }
}

const sides = [
  {
    icon: SendIcon,
    label: 'Sender',
    title: 'When you hand work over',
    points: ['Write notes and link PRs', 'Review and approve the AI brief', 'Confirm the receiver got it right'],
  },
  {
    icon: InboxIcon,
    label: 'Receiver',
    title: 'When you pick work up',
    points: ['Read the approved brief', 'Ask the sender questions', 'Restate the next steps in your words'],
  },
]

const flow = [
  { icon: FileTextIcon, title: 'Sender writes notes', text: 'Progress, decisions, blockers and links.' },
  { icon: SparklesIcon, title: 'AI drafts a brief', text: 'The sender edits and approves it.' },
  { icon: MessagesSquareIcon, title: 'Receiver restates', text: 'The AI flags possible misunderstandings.' },
  { icon: CheckCircle2Icon, title: 'Sender confirms', text: 'Or asks for a revision until it matches.' },
]
</script>

<template>
  <div class="flex flex-col gap-12 py-4 sm:py-10">
    <!-- Phones stack hero, sign-in, then the explanation; wide screens put sign-in beside both. -->
    <div class="grid items-start gap-10 lg:grid-cols-[minmax(0,1fr)_24rem] lg:gap-x-12">
      <section
        class="flex flex-col items-center gap-4 text-center motion-safe:animate-in motion-safe:fade-in-0 lg:items-start lg:pt-6 lg:text-left"
      >
        <Badge variant="outline" class="bg-card px-3 py-1 text-xs">
          <SparklesIcon data-icon="inline-start" class="text-ai" />
          AI-assisted developer handoffs
        </Badge>
        <h1 class="max-w-2xl font-heading text-4xl font-semibold tracking-tight text-balance sm:text-5xl">
          Hand over work without losing the context
        </h1>
        <p class="max-w-xl text-lg text-balance text-muted-foreground">
          Your notes and PRs become a structured brief. The receiver restates it, and the AI checks that you both mean
          the same thing.
        </p>
      </section>

      <form
        novalidate
        :aria-busy="busy"
        aria-labelledby="auth-h"
        class="lg:col-start-2 lg:row-span-2 lg:row-start-1"
        @submit.prevent="submit"
      >
        <Card>
          <CardHeader>
            <CardTitle>
              <h2 id="auth-h" class="font-heading text-xl font-semibold">
                {{ mode === 'login' ? 'Sign in' : 'Create an account' }}
              </h2>
            </CardTitle>
            <CardDescription>
              {{ mode === 'login' ? 'Welcome back.' : 'One account works for both sides of a handoff.' }}
            </CardDescription>
          </CardHeader>
          <CardContent>
            <fieldset :disabled="busy" class="contents">
              <FieldGroup>
                <Field :data-invalid="!!shown.username">
                  <FieldLabel for="username">Username</FieldLabel>
                  <Input
                    id="username"
                    v-model="username"
                    autocomplete="username"
                    autocapitalize="none"
                    spellcheck="false"
                    :aria-invalid="!!shown.username"
                    aria-describedby="username-d username-e"
                  />
                  <FieldError v-if="shown.username" id="username-e">{{ shown.username }}</FieldError>
                  <!-- The rule hint hides while an error shows: the error repeats it or replaces it. -->
                  <FieldDescription v-if="mode === 'register' && !shown.username" id="username-d">
                    3–32 letters, digits, “_” or “-”.
                  </FieldDescription>
                </Field>
                <Field :data-invalid="!!shown.password">
                  <FieldLabel for="password">Password</FieldLabel>
                  <InputGroup>
                    <InputGroupInput
                      id="password"
                      v-model="password"
                      :type="showPassword ? 'text' : 'password'"
                      :autocomplete="mode === 'login' ? 'current-password' : 'new-password'"
                      :aria-invalid="!!shown.password"
                      aria-describedby="password-d password-e"
                    />
                    <InputGroupAddon align="inline-end">
                      <InputGroupButton
                        size="icon-xs"
                        :aria-label="showPassword ? 'Hide password' : 'Show password'"
                        data-test="toggle-password"
                        @click="showPassword = !showPassword"
                      >
                        <EyeOffIcon v-if="showPassword" />
                        <EyeIcon v-else />
                      </InputGroupButton>
                    </InputGroupAddon>
                  </InputGroup>
                  <FieldError v-if="shown.password" id="password-e">{{ shown.password }}</FieldError>
                  <FieldDescription v-if="mode === 'register' && !shown.password" id="password-d">
                    At least 8 characters.
                  </FieldDescription>
                </Field>
                <ErrorAlert
                  :message="formError"
                  :title="mode === 'login' ? 'Could not sign in' : 'Could not register'"
                />
                <Alert role="note" class="border-warning/30 bg-warning/10 text-warning">
                  <TriangleAlertIcon />
                  <AlertTitle>Prototype sign-in</AlertTitle>
                  <AlertDescription class="text-foreground">
                    Passwords are hashed, but sessions never expire and there is no password reset or rate limiting.
                    Don’t reuse a real password.
                  </AlertDescription>
                </Alert>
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

      <section aria-labelledby="sides-h" class="flex flex-col gap-4">
        <div class="flex flex-col gap-1 text-center lg:text-left">
          <h2 id="sides-h" class="font-heading text-xl font-semibold">One account, both sides</h2>
          <p class="text-muted-foreground">
            You’re the sender of the handoffs you create and the receiver of the ones sent to you.
          </p>
        </div>
        <ul class="grid gap-4 sm:grid-cols-2">
          <li v-for="s in sides" :key="s.label" class="flex gap-4 rounded-2xl border bg-card p-5 shadow-xs">
            <span
              class="flex size-11 shrink-0 items-center justify-center rounded-xl bg-accent text-primary"
              aria-hidden="true"
            >
              <component :is="s.icon" class="size-5" />
            </span>
            <div class="flex flex-col gap-3">
              <div class="flex flex-col gap-0.5">
                <span class="text-xs font-medium tracking-wide text-primary uppercase">{{ s.label }}</span>
                <h3 class="font-heading text-lg font-semibold">{{ s.title }}</h3>
              </div>
              <ul class="flex flex-col gap-1.5 text-sm text-muted-foreground">
                <li v-for="pt in s.points" :key="pt" class="flex items-start gap-2">
                  <CheckCircle2Icon class="mt-0.5 size-4 shrink-0 text-primary" aria-hidden="true" />
                  {{ pt }}
                </li>
              </ul>
            </div>
          </li>
        </ul>
      </section>
    </div>

    <section aria-labelledby="how-h" class="flex flex-col gap-6">
      <h2 id="how-h" class="text-center font-heading text-xl font-semibold">How a handoff works</h2>
      <ol class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <li v-for="(f, i) in flow" :key="f.title" class="flex gap-3 rounded-xl border bg-card/60 p-4 lg:flex-col">
          <span
            class="flex size-9 shrink-0 items-center justify-center rounded-lg bg-muted text-muted-foreground"
            aria-hidden="true"
          >
            <component :is="f.icon" class="size-4.5" />
          </span>
          <div class="flex flex-col gap-0.5">
            <span class="text-xs text-muted-foreground tabular-nums">Step {{ i + 1 }}</span>
            <span class="font-medium">{{ f.title }}</span>
            <span class="text-sm text-muted-foreground">{{ f.text }}</span>
          </div>
        </li>
      </ol>
    </section>
  </div>
</template>
